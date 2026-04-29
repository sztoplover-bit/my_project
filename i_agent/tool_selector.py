"""Per-turn tool exposure selection."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field

from .tool_types import ToolEntry


@dataclass(slots=True)
class ToolTurnContext:
    tool_search_enabled: bool = False
    discovered_tool_names: set[str] = field(default_factory=set)
    force_include_tools: set[str] = field(default_factory=set)
    force_exclude_tools: set[str] = field(default_factory=set)


class ToolSelector:
    """Decides which policy-allowed tools are visible in the current model turn."""

    def select(self, tools: list[ToolEntry], context: ToolTurnContext | None = None) -> list[ToolEntry]:
        context = context or ToolTurnContext()
        by_name = {tool.name: tool for tool in tools}
        selected: OrderedDict[str, ToolEntry] = OrderedDict()

        for tool in tools:
            if tool.always_load or not tool.should_defer:
                selected[tool.name] = tool
                continue
            if context.tool_search_enabled and tool.name in context.discovered_tool_names:
                selected[tool.name] = tool

        if context.tool_search_enabled and "ToolSearch" in by_name:
            selected["ToolSearch"] = by_name["ToolSearch"]

        for name in context.force_include_tools:
            tool = by_name.get(name)
            if tool is not None:
                selected[name] = tool

        for name in context.force_exclude_tools:
            selected.pop(name, None)

        return [tool for tool in tools if tool.name in selected]
