"""Compatibility re-export for the public :mod:`rid.tools` API.

New application code should import from ``rid.tools``.
"""

from rid.tools import (
    ToolCall,
    ToolError,
    ToolNotFoundError,
    ToolRegistry,
    ToolResult,
    ToolSpec,
    ToolValidationError,
)

__all__ = (
    "ToolCall",
    "ToolError",
    "ToolNotFoundError",
    "ToolRegistry",
    "ToolResult",
    "ToolSpec",
    "ToolValidationError",
)
