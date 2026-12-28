"""Stable RID V3 Core top-level API signature snapshot for 3.0.0."""
from inspect import signature

import rid_v3


def test_stable_api_parameter_names_are_frozen():
    expected = {
        "TensorEngine": ("memory_limit_bytes",),
        "TensorEngine.tensor": ("self", "values", "shape", "requires_grad", "dtype"),
        "add": ("left", "right"),
        "subtract": ("left", "right"),
        "multiply": ("left", "right"),
        "divide": ("left", "right"),
        "negate": ("tensor",),
        "exp": ("tensor",),
        "log": ("tensor",),
        "sqrt": ("tensor",),
        "sum": ("tensor", "axis", "keepdims"),
        "mean": ("tensor", "axis", "keepdims"),
        "dot": ("left", "right"),
        "matmul": ("left", "right"),
        "batched_matmul": ("left", "right"),
        "reshape": ("tensor", "shape"),
        "flatten": ("tensor", "start_dim", "end_dim"),
        "permute": ("tensor", "dims"),
        "transpose": ("tensor", "dim0", "dim1"),
        "squeeze": ("tensor", "axis"),
        "unsqueeze": ("tensor", "axis"),
        "broadcast_to": ("tensor", "shape"),
        "slice_tensor": ("tensor", "key"),
        "gather": ("tensor", "indices", "axis"),
        "permute_view": ("tensor", "dims"),
        "slice_view": ("tensor", "key"),
        "broadcast_to_view": ("tensor", "shape"),
        "jvp": ("output", "primals", "tangents", "create_graph"),
        "serialize_tensor": ("tensor",),
        "deserialize_tensor": ("data", "engine"),
    }
    objects = {
        name: getattr(rid_v3, name)
        for name in expected
        if "." not in name
    }
    objects["TensorEngine.tensor"] = rid_v3.TensorEngine.tensor

    for name, parameters in expected.items():
        assert tuple(signature(objects[name]).parameters) == parameters, name


def test_experimental_facade_helpers_are_not_in_stable_all():
    experimental = {
        "SynchronousGradientReducer",
        "SynchronousDataParallelTrainer",
        "ProcessBackedSynchronousTrainer",
        "save_distributed_checkpoint",
        "load_distributed_checkpoint",
        "MetricComparison",
        "PromotionPolicy",
        "CandidatePromotionGate",
        "GovernanceLedger",
        "CandidateTrainingLifecycle",
    }
    assert experimental.isdisjoint(rid_v3.__all__)
    assert all(hasattr(rid_v3, name) for name in experimental)
