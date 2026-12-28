"""RID V3 Core package facade.

The names in __all__ define the proposed stable top-level API for 3.0.0.
The currently published 0.1.1 release remains experimental; compatibility
guarantees begin only with the first qualified 3.0.0 stable release.

Advanced training, distributed execution, governance, serving, and multimodal
APIs remain importable from their modules (and selected facade names remain
available for experimentation), but are outside the stable top-level contract.
See docs/rid-v3/TENSOR_API_CONTRACT.md.
"""

__version__ = "3.0.0"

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
