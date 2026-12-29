"""RID V3 Core package facade.

The names in __all__ define the stable top-level API for RIDPy 3.1.0.
RIDPy 3.0.0 remains supported; 3.1.0 adds validated function-tool execution.

Advanced training, distributed execution, governance, serving, and multimodal
APIs remain importable from their modules unless explicitly exported. See
docs/rid-v3/TENSOR_API_CONTRACT.md and docs/rid-v3/TOOL_EXECUTION_API.md.
"""


from .dtype import DType
from .memory import AllocationCategory, MemoryBudget, Reservation
from .tensor import Tensor, TensorEngine
from .ops import (
    add,
    broadcast_to,
    broadcast_to_view,
    divide,
    dot,
    exp,
    flatten,
    gather,
    log,
    matmul,
    mean,
    multiply,
    negate,
    permute,
    permute_view,
    reshape,
    slice_tensor,
    slice_view,
    squeeze,
    sqrt,
    subtract,
    sum,
    transpose,
    unsqueeze,
)
from .linalg import matmul as batched_matmul
from .distributed import SynchronousDataParallelTrainer, SynchronousGradientReducer
from .process_training import ProcessBackedSynchronousTrainer
from .distributed_checkpoint import load_distributed_checkpoint, save_distributed_checkpoint
from .governance import CandidatePromotionGate, GovernanceLedger, MetricComparison, PromotionPolicy
from .candidate_lifecycle import CandidateTrainingLifecycle
from rid_v3.autograd import jvp
from .tools import ToolCall, ToolError, ToolNotFoundError, ToolRegistry, ToolResult, ToolSpec, ToolValidationError
from .serialization import (
    SerializationError,
    UnsupportedFormatError,
    deserialize_tensor,
    serialize_tensor,
)

# Only these names are covered by the 3.0.0 stable top-level API contract.
__all__ = (
    "DType",
    "AllocationCategory",
    "MemoryBudget",
    "Reservation",
    "Tensor",
    "TensorEngine",
    "add",
    "subtract",
    "multiply",
    "divide",
    "negate",
    "exp",
    "log",
    "sqrt",
    "sum",
    "mean",
    "dot",
    "matmul",
    "batched_matmul",
    "reshape",
    "flatten",
    "permute",
    "transpose",
    "squeeze",
    "unsqueeze",
    "broadcast_to",
    "slice_tensor",
    "gather",
    "permute_view",
    "slice_view",
    "broadcast_to_view",
    "jvp",
    "serialize_tensor",
    "deserialize_tensor",
    "SerializationError",
    "UnsupportedFormatError",
)
