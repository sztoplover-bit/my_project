"""Mode and role level tool filtering."""

from __future__ import annotations

from dataclasses import dataclass, field

from .tool_types import ToolCategory, ToolEntry, ToolRiskLevel


@dataclass(slots=True)
class ToolPolicyContext:
    permission_mode: str = "default"
    agent_type: str = "default"
    is_subagent: bool = False
    is_async_agent: bool = False
    additional_allowed_tools: set[str] = field(default_factory=set)
    explicit_disallowed_tools: set[str] = field(default_factory=set)


class ToolPolicy:
    """Pure policy filtering. No per-turn discovery or schema rendering here."""

    def apply(self, tools: list[ToolEntry], context: ToolPolicyContext | None = None) -> list[ToolEntry]:
        context = context or ToolPolicyContext()
        selected: list[ToolEntry] = []

        for tool in tools:
            if tool.name in context.explicit_disallowed_tools:
                continue
            if tool.name in context.additional_allowed_tools:
                selected.append(tool)
                continue
            if not self._allowed_by_mode(tool, context):
                continue
            selected.append(tool)

        return selected

    def _allowed_by_mode(self, tool: ToolEntry, context: ToolPolicyContext) -> bool:
        if context.permission_mode == "read_only" and not tool.read_only:
            return False
        if context.permission_mode in {"safe", "restricted"} and tool.risk_level == ToolRiskLevel.HIGH:
            return False
        if context.agent_type in {"reviewer", "explorer"} and tool.category not in {
            ToolCategory.READ,
            ToolCategory.SEARCH,
        }:
            return False
        if context.is_async_agent and not tool.concurrency_safe:
            return False
        return True
