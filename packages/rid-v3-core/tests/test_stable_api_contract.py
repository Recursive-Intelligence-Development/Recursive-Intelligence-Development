"""Stable RID V3 Core top-level API signature snapshot for 3.0.0."""
from inspect import Parameter, signature

import rid_v3
from rid_v3 import DType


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


def test_stable_api_defaults_and_keyword_only_parameters_are_frozen():
    defaults = {
        "TensorEngine.tensor": {"requires_grad": False, "dtype": DType.FLOAT64},
        "sum": {"axis": None, "keepdims": False},
        "mean": {"axis": None, "keepdims": False},
        "flatten": {"start_dim": 0, "end_dim": -1},
        "transpose": {"dim0": 0, "dim1": 1},
        "squeeze": {"axis": None},
        "gather": {"axis": 0},
        "jvp": {"create_graph": False},
        "deserialize_tensor": {"engine": None},
    }
    keyword_only = {
        "TensorEngine.tensor": ("requires_grad", "dtype"),
        "sum": ("keepdims",),
        "mean": ("keepdims",),
        "jvp": ("create_graph",),
        "deserialize_tensor": ("engine",),
    }
    objects = {
        name: getattr(rid_v3, name)
        for name in set(defaults) | set(keyword_only)
        if "." not in name
    }
    objects["TensorEngine.tensor"] = rid_v3.TensorEngine.tensor

    for name in set(defaults) | set(keyword_only):
        parameters = signature(objects[name]).parameters
        actual_defaults = {
            parameter.name: parameter.default
            for parameter in parameters.values()
            if parameter.default is not Parameter.empty
        }
        assert actual_defaults == defaults.get(name, {}), name
        actual_keyword_only = tuple(
            parameter.name
            for parameter in parameters.values()
            if parameter.kind is Parameter.KEYWORD_ONLY
        )
        assert actual_keyword_only == keyword_only.get(name, ()), name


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
