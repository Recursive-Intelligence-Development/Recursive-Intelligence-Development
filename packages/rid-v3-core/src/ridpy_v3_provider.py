"""Installed RIDPy V3 provider metadata and implementation bridge."""
from __future__ import annotations

import sys
import rid_v3 as _implementation

__version__ = "3.2.0"
__path__ = _implementation.__path__
__all__ = _implementation.__all__
__ridpy_implementation__ = _implementation

def __getattr__(name: str):
    return getattr(_implementation, name)
