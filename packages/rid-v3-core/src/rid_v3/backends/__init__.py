"""Optional hardware and portable execution backends for RID v3.

Backend implementations are loaded lazily and never imported by the CPU tensor
path. Importing a backend class does not initialize or require its runtime.
"""
from __future__ import annotations

from typing import Any

__all__ = (
    "CudaBackend", "CudaUnavailableError",
    "WasmBackend", "WasmUnavailableError",
)


def __getattr__(name: str) -> Any:
    if name in {"CudaBackend", "CudaUnavailableError"}:
        from .cuda import CudaBackend, CudaUnavailableError
        return {"CudaBackend": CudaBackend, "CudaUnavailableError": CudaUnavailableError}[name]
    if name in {"WasmBackend", "WasmUnavailableError"}:
        from .wasm import WasmBackend, WasmUnavailableError
        return {"WasmBackend": WasmBackend, "WasmUnavailableError": WasmUnavailableError}[name]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
