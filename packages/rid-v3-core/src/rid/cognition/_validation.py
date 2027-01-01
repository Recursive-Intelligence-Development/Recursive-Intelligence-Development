"""Shared validation and defensive JSON snapshot helpers."""
from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any


def non_empty_text(value: str, field: str, *, maximum: int = 512) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field} must be a string")
    value = value.strip()
    if not value or len(value) > maximum:
        raise ValueError(f"{field} must contain 1 to {maximum} characters")
    return value


def json_snapshot(value: Mapping[str, Any], field: str) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{field} must be a mapping")
    try:
        encoded = json.dumps(dict(value), sort_keys=True, separators=(",", ":"), allow_nan=False)
        result = json.loads(encoded)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must contain finite JSON-compatible data") from exc
    if not isinstance(result, dict):
        raise ValueError(f"{field} must be a JSON object")
    return result
