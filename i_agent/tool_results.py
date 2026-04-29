"""Structured tool execution results."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class ToolStatus(StrEnum):
    SUCCESS = "success"
    EXPECTED_FAILURE = "expected_failure"
    SYSTEM_ERROR = "system_error"


@dataclass(slots=True)
class ToolResult:
    tool_name: str
    status: ToolStatus
    output: str = ""
    error_type: str | None = None
    fatal: bool = False
    retryable: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)
    artifacts: list[Any] = field(default_factory=list)
    execution_ms: float | None = None
    touched_files: list[str] = field(default_factory=list)

    @classmethod
    def success(
        cls,
        tool_name: str,
        output: Any = "",
        **kwargs: Any,
    ) -> "ToolResult":
        return cls(
            tool_name=tool_name,
            status=ToolStatus.SUCCESS,
            output=str(output),
            **kwargs,
        )

    @classmethod
    def expected_failure(
        cls,
        tool_name: str,
        output: Any = "",
        error_type: str | None = None,
        retryable: bool = False,
        **kwargs: Any,
    ) -> "ToolResult":
        return cls(
            tool_name=tool_name,
            status=ToolStatus.EXPECTED_FAILURE,
            output=str(output),
            error_type=error_type,
            retryable=retryable,
            **kwargs,
        )

    @classmethod
    def system_error(
        cls,
        tool_name: str,
        output: Any = "",
        error_type: str | None = None,
        fatal: bool = True,
        retryable: bool = False,
        **kwargs: Any,
    ) -> "ToolResult":
        return cls(
            tool_name=tool_name,
            status=ToolStatus.SYSTEM_ERROR,
            output=str(output),
            error_type=error_type,
            fatal=fatal,
            retryable=retryable,
            **kwargs,
        )

    def to_model_content(self) -> str:
        if self.status == ToolStatus.SUCCESS:
            return self.output

        prefix = f"[{self.status.value}]"
        if self.error_type:
            prefix = f"{prefix} {self.error_type}:"
        return f"{prefix} {self.output}".strip()
