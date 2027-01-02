"""RIDPy V3 provider backed by the public, unversioned RID namespace."""
from __future__ import annotations

import rid as _implementation
from rid.autograd import jvp
from rid.dtype import DType
from rid.memory import AllocationCategory, MemoryBudget, Reservation
from rid.ops import (
    add, broadcast_to, broadcast_to_view, divide, dot, exp, flatten, gather,
    log, matmul, mean, multiply, negate, permute, permute_view, reshape,
    slice_tensor, slice_view, squeeze, sqrt, subtract, sum, transpose, unsqueeze,
)
from rid.linalg import matmul as batched_matmul
from rid.serialization import (
    SerializationError, UnsupportedFormatError, deserialize_tensor, serialize_tensor,
)
from rid.tensor import Tensor, TensorEngine

__version__ = "3.3.0"
__path__ = _implementation.__path__
__ridpy_implementation__ = _implementation
__all__ = (
    "DType", "AllocationCategory", "MemoryBudget", "Reservation", "Tensor",
    "TensorEngine", "add", "subtract", "multiply", "divide", "negate", "exp",
    "log", "sqrt", "sum", "mean", "dot", "matmul", "batched_matmul",
    "reshape", "flatten", "permute", "transpose", "squeeze", "unsqueeze",
    "broadcast_to", "slice_tensor", "gather", "permute_view", "slice_view",
    "broadcast_to_view", "jvp", "serialize_tensor", "deserialize_tensor",
    "SerializationError", "UnsupportedFormatError",
)
