"""Installed RIDPy V3 provider metadata and implementation bridge."""
from __future__ import annotations

import sys
import rid_v3 as _implementation

__version__ = "3.0.0"
__path__ = _implementation.__path__
__all__ = _implementation.__all__
__ridpy_implementation__ = _implementation

for _name, _module in tuple(sys.modules.items()):
    if _name.startswith("rid_v3."):
        sys.modules.setdefault("ridpy." + _name[len("rid_v3."):], _module)


def __getattr__(name: str):
    return getattr(_implementation, name)
