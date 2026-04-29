"""QueryEngine and generic model/tool query loop."""

from __future__ import annotations

import inspect
import json
from dataclasses import dataclass, field
from typing import Any, Protocol

from .builtins import create_default_registry
from .tool_executor import ToolExecutor
from .tool_policy import ToolPolicy, ToolPolicyContext
from .tool_pool import ToolPoolBuilder, ToolPoolContext
from .tool_registry import ToolRegistry
from .tool_renderer import ToolRenderer
from .tool_results import ToolResult
from .tool_selector import ToolSelector, ToolTurnContext
from .tool_types import ToolEntry


class LLMClient(Protocol):
    def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Any:
        ...


@dataclass(slots=True)
class ToolExposureSnapshot:
    pool_tools: list[str]
    policy_tools: list[str]
    selected_tools: list[str]


@dataclass(slots=True)
class QueryResult:
    messages: list[dict[str, Any]]
    final_response: Any
    tool_results: list[ToolResult] = field(default_factory=list)
    exposures: list[ToolExposureSnapshot] = field(default_factory=list)


class QueryEngine:
    """Keeps the query loop generic while recalculating tool exposure every turn."""

    def __init__(
        self,
        llm_client: LLMClient | Any,
        registry: ToolRegistry | None = None,
        *,
        workspace_root: str = ".",
        mcp_tools: list[ToolEntry] | None = None,
        dynamic_tools: list[ToolEntry] | None = None,
        policy: ToolPolicy | None = None,
        selector: ToolSelector | None = None,
        renderer: ToolRenderer | None = None,
        max_rounds: int = 8,
    ) -> None:
        self.llm_client = llm_client
        self.registry = registry or create_default_registry(workspace_root)
        self.pool_builder = ToolPoolBuilder(self.registry, mcp_tools=mcp_tools, dynamic_tools=dynamic_tools)
        self.policy = policy or ToolPolicy()
        self.selector = selector or ToolSelector()
        self.renderer = renderer or ToolRenderer()
        self.max_rounds = max_rounds

    async def query(
        self,
        user_input: str,
        *,
        messages: list[dict[str, Any]] | None = None,
        pool_context: ToolPoolContext | None = None,
        policy_context: ToolPolicyContext | None = None,
        turn_context: ToolTurnContext | None = None,
    ) -> QueryResult:
        history = list(messages or [])
        history.append({"role": "user", "content": user_input})
        tool_results: list[ToolResult] = []
        exposures: list[ToolExposureSnapshot] = []
        final_response: Any = None

        for _ in range(self.max_rounds):
            pool_tools = self.pool_builder.build(pool_context)
            policy_tools = self.policy.apply(pool_tools, policy_context)
            selected_tools = self.selector.select(policy_tools, turn_context)
            rendered_tools = self.renderer.render(selected_tools)
            exposures.append(
                ToolExposureSnapshot(
                    pool_tools=[tool.name for tool in pool_tools],
                    policy_tools=[tool.name for tool in policy_tools],
                    selected_tools=[tool.name for tool in selected_tools],
                )
            )

            response = await self._complete(history, rendered_tools)
            final_response = response
            assistant_message = self._assistant_message(response)
            history.append(assistant_message)

            tool_calls = self._tool_calls(response)
            if not tool_calls:
                break

            executor = ToolExecutor(selected_tools)
            for tool_call in tool_calls:
                result = await executor.execute(tool_call["name"], tool_call.get("arguments", {}))
                tool_results.append(result)
                history.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.get("id"),
                        "name": result.tool_name,
                        "content": result.to_model_content(),
                    }
                )

        return QueryResult(
            messages=history,
            final_response=final_response,
            tool_results=tool_results,
            exposures=exposures,
        )

    async def _complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Any:
        if hasattr(self.llm_client, "complete"):
            response = self.llm_client.complete(messages=messages, tools=tools)
        else:
            response = self.llm_client(messages=messages, tools=tools)
        if inspect.isawaitable(response):
            return await response
        return response

    def _assistant_message(self, response: Any) -> dict[str, Any]:
        content = self._field(response, "content", "")
        message: dict[str, Any] = {"role": "assistant", "content": content}
        tool_calls = self._field(response, "tool_calls", None)
        if tool_calls:
            message["tool_calls"] = tool_calls
        return message

    def _tool_calls(self, response: Any) -> list[dict[str, Any]]:
        raw_calls = self._field(response, "tool_calls", []) or []
        normalized: list[dict[str, Any]] = []

        for index, call in enumerate(raw_calls):
            name = self._field(call, "name", None)
            arguments = self._field(call, "arguments", None)
            call_id = self._field(call, "id", f"tool_call_{index}")

            function = self._field(call, "function", None)
            if function is not None:
                name = name or self._field(function, "name", None)
                arguments = arguments if arguments is not None else self._field(function, "arguments", {})

            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError:
                    arguments = {"__raw_arguments": arguments}
            if name:
                normalized.append({"id": call_id, "name": name, "arguments": arguments or {}})

        return normalized

    def _field(self, value: Any, key: str, default: Any = None) -> Any:
        if isinstance(value, dict):
            return value.get(key, default)
        return getattr(value, key, default)
