"""Registry for all known tools and their metadata."""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Iterable

from .tool_types import ToolEntry


class ToolRegistry:
    """Stores tool definitions without doing runtime selection."""

    def __init__(self, tools: Iterable[ToolEntry] | None = None) -> None:
        self._tools: OrderedDict[str, ToolEntry] = OrderedDict()
        for tool in tools or ():
            self.register(tool)

    def register(self, tool: ToolEntry) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> ToolEntry | None:
        return self._tools.get(name)

    def require(self, name: str) -> ToolEntry:
        tool = self.get(name)
        if tool is None:
            raise KeyError(f"Unknown tool: {name}")
        return tool

    def all(self) -> list[ToolEntry]:
        return list(self._tools.values())

    def names(self) -> list[str]:
        return list(self._tools.keys())
