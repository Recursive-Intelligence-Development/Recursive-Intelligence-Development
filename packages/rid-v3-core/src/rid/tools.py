"""Explicit, schema-validated function-tool execution for RID applications.

Tool functions are trusted application code. This module validates model- or
user-produced arguments before dispatch, but it is not a Python sandbox.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import math
import re
from typing import Any, Callable, Mapping


_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]{0,63}$")


class ToolError(ValueError):
    """Base class for tool definition and dispatch errors."""


class ToolValidationError(ToolError):
    """Raised when a tool call does not satisfy its declared JSON schema."""


class ToolNotFoundError(ToolError):
    """Raised when a call names a tool that is not registered."""


@dataclass(frozen=True)
class ToolSpec:
    """A named callable and the JSON Schema object describing its arguments."""

    name: str
    function: Callable[..., Any] = field(repr=False, compare=False)
    description: str = ""
    parameters: Mapping[str, Any] = field(
        default_factory=lambda: {"type": "object", "properties": {}, "additionalProperties": False}
    )

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not _NAME_RE.fullmatch(self.name):
            raise ValueError("tool name must match [A-Za-z_][A-Za-z0-9_-]{0,63}")
        if not callable(self.function):
            raise TypeError("tool function must be callable")
        if not isinstance(self.description, str):
            raise TypeError("tool description must be a string")
        if not isinstance(self.parameters, Mapping):
            raise TypeError("tool parameters must be a JSON Schema object")
        schema = dict(self.parameters)
        if schema.get("type") != "object":
            raise ValueError("tool parameters schema must have type='object'")
        if not isinstance(schema.get("properties", {}), Mapping):
            raise TypeError("tool schema properties must be a mapping")
        if any(not isinstance(key, str) or not isinstance(value, Mapping)
               for key, value in schema.get("properties", {}).items()):
            raise TypeError("tool schema property names and schemas must be strings and mappings")
        if type(schema.get("additionalProperties", False)) is not bool:
            raise TypeError("tool schema additionalProperties must be a boolean")
        required = schema.get("required", [])
        if not isinstance(required, list) or any(not isinstance(item, str) for item in required):
            raise TypeError("tool schema required must be a list of strings")
        properties = schema.get("properties", {})
        unknown = set(required) - set(properties)
        if unknown:
            raise ValueError(f"required tool properties are undefined: {sorted(unknown)}")
        try:
            frozen_schema = json.loads(json.dumps(schema, allow_nan=False))
        except (TypeError, ValueError) as exc:
            raise TypeError("tool schema must contain only JSON-compatible values") from exc
        object.__setattr__(self, "parameters", frozen_schema)

    def to_dict(self) -> dict[str, Any]:
        """Return a provider-neutral function-tool declaration."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": json.loads(json.dumps(self.parameters)),
            },
        }


@dataclass(frozen=True)
class ToolCall:
    """A requested tool invocation; arguments may be a mapping or JSON text."""

    name: str
    arguments: Mapping[str, Any] | str
    call_id: str = ""

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "ToolCall":
        if not isinstance(value, Mapping):
            raise TypeError("tool call must be a mapping")
        function = value.get("function", value)
        if not isinstance(function, Mapping):
            raise ToolValidationError("tool call function must be an object")
        return cls(
            name=function.get("name", ""),
            arguments=function.get("arguments", {}),
            call_id=str(value.get("id", "")),
        )


@dataclass(frozen=True)
class ToolResult:
    """A structured success or failure returned by ToolRegistry.execute."""

    call_id: str
    name: str
    output: Any = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None

    def to_dict(self) -> dict[str, Any]:
        return {
            "call_id": self.call_id,
            "name": self.name,
            "ok": self.ok,
            "output": self.output,
            "error": self.error,
        }


def _matches_type(value: Any, expected: str) -> bool:
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return type(value) is int
    if expected == "number":
        return type(value) is int or (type(value) is float and math.isfinite(value))
    if expected == "boolean":
        return type(value) is bool
    if expected == "object":
        return isinstance(value, Mapping)
    if expected == "array":
        return isinstance(value, list)
    if expected == "null":
        return value is None
    return False


def _validate_value(value: Any, schema: Mapping[str, Any], path: str) -> None:
    expected = schema.get("type")
    if expected is not None and (not isinstance(expected, str) or not _matches_type(value, expected)):
        raise ToolValidationError(f"{path} must be {expected}")
    if "enum" in schema and value not in schema["enum"]:
        raise ToolValidationError(f"{path} is not an allowed value")
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            raise ToolValidationError(f"{path} is shorter than minLength")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            raise ToolValidationError(f"{path} is longer than maxLength")
    if type(value) in (int, float):
        if "minimum" in schema and value < schema["minimum"]:
            raise ToolValidationError(f"{path} is below minimum")
        if "maximum" in schema and value > schema["maximum"]:
            raise ToolValidationError(f"{path} is above maximum")
    if isinstance(value, Mapping):
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        missing = [key for key in required if key not in value]
        if missing:
            raise ToolValidationError(f"{path} is missing required properties: {missing}")
        if schema.get("additionalProperties", True) is False:
            extras = set(value) - set(properties)
            if extras:
                raise ToolValidationError(f"{path} has unexpected properties: {sorted(extras)}")
        for key, item in value.items():
            if key in properties:
                _validate_value(item, properties[key], f"{path}.{key}")
    if isinstance(value, list) and isinstance(schema.get("items"), Mapping):
        for index, item in enumerate(value):
            _validate_value(item, schema["items"], f"{path}[{index}]")


class ToolRegistry:
    """An explicit allowlist of callable tools with bounded dispatch."""

    def __init__(self, *, max_calls: int = 8) -> None:
        if type(max_calls) is not int or max_calls <= 0:
            raise ValueError("max_calls must be a positive integer")
        self.max_calls = max_calls
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if not isinstance(spec, ToolSpec):
            raise TypeError("register expects a ToolSpec")
        if spec.name in self._tools:
            raise ValueError(f"tool {spec.name!r} is already registered")
        self._tools[spec.name] = spec

    def unregister(self, name: str) -> None:
        if name not in self._tools:
            raise ToolNotFoundError(f"tool {name!r} is not registered")
        del self._tools[name]

    def get(self, name: str) -> ToolSpec:
        try:
            return self._tools[name]
        except KeyError:
            raise ToolNotFoundError(f"tool {name!r} is not registered") from None

    def describe(self) -> list[dict[str, Any]]:
        return [self._tools[name].to_dict() for name in sorted(self._tools)]

    def execute(self, call: ToolCall | Mapping[str, Any]) -> ToolResult:
        if isinstance(call, Mapping):
            call = ToolCall.from_dict(call)
        if not isinstance(call, ToolCall):
            raise TypeError("execute expects a ToolCall or mapping")
        spec = self.get(call.name)
        arguments = call.arguments
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError as exc:
                raise ToolValidationError(f"tool arguments are not valid JSON: {exc.msg}") from exc
        if not isinstance(arguments, Mapping):
            raise ToolValidationError("tool arguments must decode to a JSON object")
        if any(not isinstance(key, str) for key in arguments):
            raise ToolValidationError("tool argument names must be strings")
        _validate_value(arguments, spec.parameters, "arguments")
        try:
            output = spec.function(**dict(arguments))
        except Exception as exc:
            return ToolResult(call.call_id, call.name, error=f"{type(exc).__name__}: {exc}")
        return ToolResult(call.call_id, call.name, output=output)

    def execute_many(self, calls) -> list[ToolResult]:
        batch = []
        for call in calls:
            if len(batch) >= self.max_calls:
                raise ToolValidationError(
                    f"tool batch exceeds max_calls={self.max_calls}"
                )
            batch.append(call)
        return [self.execute(call) for call in batch]
