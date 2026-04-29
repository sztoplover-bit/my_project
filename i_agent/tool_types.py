"""Shared tool metadata types."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from .tool_results import ToolResult


class ToolSource(StrEnum):
    BUILT_IN = "built_in"
    MCP = "mcp"
    DYNAMIC = "dynamic"


class ToolCategory(StrEnum):
    READ = "read"
    SEARCH = "search"
    EDIT = "edit"
    COMMAND = "command"
    OTHER = "other"


class ToolRiskLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


ToolCallable = Callable[[dict[str, Any]], ToolResult | str | dict[str, Any] | Awaitable[ToolResult | str | dict[str, Any]]]


@dataclass(slots=True)
class ToolEntry:
    name: str
    source: ToolSource | str
    category: ToolCategory | str
    read_only: bool
    concurrency_safe: bool
    risk_level: ToolRiskLevel | str
    should_defer: bool
    always_load: bool
    raw_description: str
    model_description: str
    search_hint: str = ""
    max_result_chars: int | None = None
    enabled: bool = True
    schema: dict[str, Any] = field(default_factory=dict)
    executor: ToolCallable | None = None

    def __post_init__(self) -> None:
        self.source = ToolSource(self.source)
        self.category = ToolCategory(self.category)
        self.risk_level = ToolRiskLevel(self.risk_level)

    @property
    def render_schema(self) -> dict[str, Any]:
        return self.schema or {"type": "object", "properties": {}, "additionalProperties": False}
