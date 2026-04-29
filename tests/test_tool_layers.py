import asyncio
import unittest

from i_agent.query_engine import QueryEngine
from i_agent.tool_policy import ToolPolicy, ToolPolicyContext
from i_agent.tool_registry import ToolRegistry
from i_agent.tool_results import ToolResult
from i_agent.tool_selector import ToolSelector, ToolTurnContext
from i_agent.tool_types import ToolCategory, ToolEntry, ToolRiskLevel, ToolSource


def make_tool(name, *, should_defer=False, always_load=False, read_only=True, risk="low", category="read"):
    return ToolEntry(
        name=name,
        source=ToolSource.BUILT_IN,
        category=category,
        read_only=read_only,
        concurrency_safe=True,
        risk_level=risk,
        should_defer=should_defer,
        always_load=always_load,
        raw_description=f"Raw description for {name}",
        model_description=f"Model description for {name}",
        schema={"type": "object", "properties": {}, "additionalProperties": False},
        executor=lambda _: ToolResult.success(name, f"{name} ok"),
    )


class ToolLayerTests(unittest.TestCase):
    def test_selector_defers_tools_until_discovered(self):
        tools = [
            make_tool("always", always_load=True, should_defer=True),
            make_tool("default"),
            make_tool("deferred", should_defer=True),
            make_tool("ToolSearch", should_defer=True, category=ToolCategory.SEARCH),
        ]

        selected = ToolSelector().select(tools, ToolTurnContext(tool_search_enabled=False))
        self.assertEqual([tool.name for tool in selected], ["always", "default"])

        selected = ToolSelector().select(
            tools,
            ToolTurnContext(tool_search_enabled=True, discovered_tool_names={"deferred"}),
        )
        self.assertEqual([tool.name for tool in selected], ["always", "default", "deferred", "ToolSearch"])

    def test_policy_filters_by_permission_mode(self):
        tools = [
            make_tool("read"),
            make_tool("edit", read_only=False, risk=ToolRiskLevel.MEDIUM, category=ToolCategory.EDIT),
        ]

        selected = ToolPolicy().apply(tools, ToolPolicyContext(permission_mode="read_only"))
        self.assertEqual([tool.name for tool in selected], ["read"])

        selected = ToolPolicy().apply(
            tools,
            ToolPolicyContext(permission_mode="read_only", additional_allowed_tools={"edit"}),
        )
        self.assertEqual([tool.name for tool in selected], ["read", "edit"])

    def test_query_engine_recomputes_exposure_each_round(self):
        registry = ToolRegistry(
            [
                make_tool("read", always_load=True),
                make_tool("deferred", should_defer=True),
            ]
        )

        class FakeLLM:
            def __init__(self):
                self.calls = 0
                self.seen_tools = []

            def complete(self, messages, tools):
                self.calls += 1
                self.seen_tools.append([tool["function"]["name"] for tool in tools])
                if self.calls == 1:
                    return {"content": "", "tool_calls": [{"id": "1", "name": "read", "arguments": {}}]}
                return {"content": "done"}

        llm = FakeLLM()
        result = asyncio.run(QueryEngine(llm, registry=registry, max_rounds=3).query("hi"))

        self.assertEqual(llm.calls, 2)
        self.assertEqual(llm.seen_tools, [["read"], ["read"]])
        self.assertEqual([snapshot.selected_tools for snapshot in result.exposures], [["read"], ["read"]])
        self.assertEqual(result.tool_results[0].status, "success")

    def test_query_engine_does_not_execute_unexposed_deferred_tool(self):
        registry = ToolRegistry(
            [
                make_tool("read", always_load=True),
                make_tool("deferred", should_defer=True),
            ]
        )

        class FakeLLM:
            def complete(self, messages, tools):
                return {"content": "", "tool_calls": [{"id": "1", "name": "deferred", "arguments": {}}]}

        result = asyncio.run(QueryEngine(FakeLLM(), registry=registry, max_rounds=1).query("hi"))

        self.assertEqual(result.exposures[0].selected_tools, ["read"])
        self.assertEqual(result.tool_results[0].status, "expected_failure")
        self.assertEqual(result.tool_results[0].error_type, "tool_not_found")


if __name__ == "__main__":
    unittest.main()
