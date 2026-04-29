"""Tool execution and result normalization."""

from __future__ import annotations

import inspect
import time
from typing import Any

from .tool_results import ToolResult
from .tool_types import ToolEntry


class ToolExecutor:
    def __init__(self, tools: list[ToolEntry]) -> None:
        self._tools = {tool.name: tool for tool in tools}

    async def execute(self, tool_name: str, arguments: dict[str, Any] | None = None) -> ToolResult:
        started = time.perf_counter()
        arguments = arguments or {}
        tool = self._tools.get(tool_name)

        if tool is None or tool.executor is None:
            return ToolResult.expected_failure(
                tool_name=tool_name,
                output=f"Tool is not available in this runtime: {tool_name}",
                error_type="tool_not_found",
            )

        try:
            raw_result = tool.executor(arguments)
            if inspect.isawaitable(raw_result):
                raw_result = await raw_result
            result = self._normalize(tool, raw_result)
        except Exception as exc:  # Program-level failures are contained here.
            result = ToolResult.system_error(
                tool_name=tool_name,
                output=str(exc),
                error_type=exc.__class__.__name__,
            )

        result.execution_ms = (time.perf_counter() - started) * 1000
        if tool.max_result_chars is not None and len(result.output) > tool.max_result_chars:
            result.output = result.output[: tool.max_result_chars]
            result.metadata["truncated"] = True
        return result

    def _normalize(self, tool: ToolEntry, raw_result: ToolResult | str | dict[str, Any]) -> ToolResult:
        if isinstance(raw_result, ToolResult):
            return raw_result
        if isinstance(raw_result, dict):
            return ToolResult.success(
                tool_name=tool.name,
                output=raw_result.get("output", raw_result),
                metadata=raw_result.get("metadata", {}),
                artifacts=raw_result.get("artifacts", []),
                touched_files=raw_result.get("touched_files", []),
            )
        return ToolResult.success(tool_name=tool.name, output=raw_result)
