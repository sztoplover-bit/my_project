"""Small built-in tools for the local coding-agent runtime."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .tool_registry import ToolRegistry
from .tool_results import ToolResult
from .tool_types import ToolCategory, ToolEntry, ToolRiskLevel, ToolSource


def create_default_registry(workspace_root: str | Path = ".") -> ToolRegistry:
    root = Path(workspace_root).resolve()
    return ToolRegistry(
        [
            _list_files_tool(root),
            _read_file_tool(root),
            _tool_search_placeholder(),
        ]
    )


def _safe_path(root: Path, value: str) -> Path | None:
    candidate = (root / value).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return None
    return candidate


def _list_files_tool(root: Path) -> ToolEntry:
    def run(args: dict[str, Any]) -> ToolResult:
        path = _safe_path(root, str(args.get("path", ".")))
        if path is None:
            return ToolResult.expected_failure("list_files", "Path escapes workspace", "path_outside_workspace")
        if not path.exists():
            return ToolResult.expected_failure("list_files", f"Path does not exist: {path}", "not_found")
        if not path.is_dir():
            return ToolResult.expected_failure("list_files", f"Path is not a directory: {path}", "not_directory")
        output = "\n".join(sorted(item.name + ("/" if item.is_dir() else "") for item in path.iterdir()))
        return ToolResult.success("list_files", output)

    return ToolEntry(
        name="list_files",
        source=ToolSource.BUILT_IN,
        category=ToolCategory.READ,
        read_only=True,
        concurrency_safe=True,
        risk_level=ToolRiskLevel.LOW,
        should_defer=False,
        always_load=True,
        raw_description="List files in a directory under the workspace root.",
        model_description="List files in a workspace directory.",
        search_hint="filesystem directory listing",
        max_result_chars=12000,
        schema={
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Workspace-relative directory path."}},
            "additionalProperties": False,
        },
        executor=run,
    )


def _read_file_tool(root: Path) -> ToolEntry:
    def run(args: dict[str, Any]) -> ToolResult:
        path = _safe_path(root, str(args.get("path", "")))
        if path is None:
            return ToolResult.expected_failure("read_file", "Path escapes workspace", "path_outside_workspace")
        if not path.exists():
            return ToolResult.expected_failure("read_file", f"File does not exist: {path}", "not_found")
        if not path.is_file():
            return ToolResult.expected_failure("read_file", f"Path is not a file: {path}", "not_file")
        return ToolResult.success("read_file", path.read_text(encoding="utf-8", errors="replace"))

    return ToolEntry(
        name="read_file",
        source=ToolSource.BUILT_IN,
        category=ToolCategory.READ,
        read_only=True,
        concurrency_safe=True,
        risk_level=ToolRiskLevel.LOW,
        should_defer=False,
        always_load=False,
        raw_description="Read a UTF-8 text file from inside the workspace root.",
        model_description="Read a UTF-8 text file from the workspace.",
        search_hint="filesystem file reader",
        max_result_chars=40000,
        schema={
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Workspace-relative file path."}},
            "required": ["path"],
            "additionalProperties": False,
        },
        executor=run,
    )


def _tool_search_placeholder() -> ToolEntry:
    def run(_: dict[str, Any]) -> ToolResult:
        return ToolResult.expected_failure(
            "ToolSearch",
            "ToolSearch discovery is not implemented in this minimal runtime.",
            error_type="not_implemented",
        )

    return ToolEntry(
        name="ToolSearch",
        source=ToolSource.BUILT_IN,
        category=ToolCategory.SEARCH,
        read_only=True,
        concurrency_safe=True,
        risk_level=ToolRiskLevel.LOW,
        should_defer=True,
        always_load=False,
        raw_description="Placeholder for deferred tool discovery. Full ToolSearch is intentionally out of scope.",
        model_description="Discover deferred tools when tool search is enabled.",
        search_hint="tool discovery deferred tools",
        max_result_chars=4000,
        schema={
            "type": "object",
            "properties": {"query": {"type": "string", "description": "Search query for tools."}},
            "required": ["query"],
            "additionalProperties": False,
        },
        executor=run,
    )
