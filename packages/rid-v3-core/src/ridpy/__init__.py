"""Public RIDPy import facade for the RID v3 native runtime.

Application code can use the top-level ridpy namespace while implementation
remains isolated in rid_v3. This facade is shipped only by the rid-v3-core
subproject; it does not change the released RIDPy V2 distribution.
"""

from rid_v3 import *  # noqa: F401,F403
from rid_v3 import __all__ as _core_exports
from rid_v3.nn import (
    Flatten, GELU, LeakyReLU, Linear, MSELoss, Module, Parameter,
    ReLU, Sequential, Sigmoid, Tanh, mse_loss,
)
from rid_v3.optim import Adagrad, Adam, AdamW, Optimizer, SGD

__all__ = [
    *_core_exports,
    "Parameter", "Module", "Linear", "ReLU", "Tanh", "Sigmoid",
    "LeakyReLU", "GELU", "Flatten", "Sequential", "MSELoss", "mse_loss",
    "Optimizer", "SGD", "Adam", "AdamW", "Adagrad",
]
