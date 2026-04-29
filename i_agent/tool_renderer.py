"""Render selected tools into provider schemas."""

from __future__ import annotations

from typing import Any

from .tool_types import ToolEntry


class ToolRenderer:
    def __init__(self, provider: str = "openai", max_description_chars: int = 512) -> None:
        self.provider = provider
        self.max_description_chars = max_description_chars

    def render(self, tools: list[ToolEntry]) -> list[dict[str, Any]]:
        if self.provider != "openai":
            raise ValueError(f"Unsupported tool schema provider: {self.provider}")
        return [self._render_openai_tool(tool) for tool in tools]

    def _render_openai_tool(self, tool: ToolEntry) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": self._trim(tool.model_description),
                "parameters": tool.render_schema,
            },
        }

    def _trim(self, description: str) -> str:
        if len(description) <= self.max_description_chars:
            return description
        return description[: self.max_description_chars - 3].rstrip() + "..."
