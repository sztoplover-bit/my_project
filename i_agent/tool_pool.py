"""Build the environment-level tool pool."""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Iterable
from dataclasses import dataclass, field

from .tool_registry import ToolRegistry
from .tool_types import ToolEntry


@dataclass(slots=True)
class ToolPoolContext:
    denied_tool_names: set[str] = field(default_factory=set)


class ToolPoolBuilder:
    """Combines registered tools into a stable, enabled runtime pool."""

    def __init__(
        self,
        registry: ToolRegistry,
        mcp_tools: Iterable[ToolEntry] | None = None,
        dynamic_tools: Iterable[ToolEntry] | None = None,
    ) -> None:
        self.registry = registry
        self.mcp_tools = list(mcp_tools or ())
        self.dynamic_tools = list(dynamic_tools or ())

    def build(self, context: ToolPoolContext | None = None) -> list[ToolEntry]:
        context = context or ToolPoolContext()
        merged: OrderedDict[str, ToolEntry] = OrderedDict()

        for tool in [*self.registry.all(), *self.mcp_tools, *self.dynamic_tools]:
            if not tool.enabled or tool.name in context.denied_tool_names:
                continue
            if tool.name not in merged:
                merged[tool.name] = tool

        return list(merged.values())
