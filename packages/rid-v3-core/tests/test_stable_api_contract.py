"""Stable public RID module API signature snapshot for the V3 provider."""
from inspect import Parameter, signature

from rid import autograd, dtype, linalg, memory, ops, serialization, tensor


def _objects():
    return {
        "TensorEngine": tensor.TensorEngine,
        "TensorEngine.tensor": tensor.TensorEngine.tensor,
        "add": ops.add, "subtract": ops.subtract, "multiply": ops.multiply,
        "divide": ops.divide, "negate": ops.negate, "exp": ops.exp,
        "log": ops.log, "sqrt": ops.sqrt, "sum": ops.sum, "mean": ops.mean,
        "dot": ops.dot, "matmul": ops.matmul, "batched_matmul": linalg.matmul,
        "reshape": ops.reshape, "flatten": ops.flatten, "permute": ops.permute,
        "transpose": ops.transpose, "squeeze": ops.squeeze, "unsqueeze": ops.unsqueeze,
        "broadcast_to": ops.broadcast_to, "slice_tensor": ops.slice_tensor,
        "gather": ops.gather, "permute_view": ops.permute_view,
        "slice_view": ops.slice_view, "broadcast_to_view": ops.broadcast_to_view,
        "jvp": autograd.jvp, "serialize_tensor": serialization.serialize_tensor,
        "deserialize_tensor": serialization.deserialize_tensor,
    }


def test_stable_api_parameter_names_are_frozen():
    expected = {
        "TensorEngine": ("memory_limit_bytes",),
        "TensorEngine.tensor": ("self", "values", "shape", "requires_grad", "dtype"),
        "add": ("left", "right"), "subtract": ("left", "right"),
        "multiply": ("left", "right"), "divide": ("left", "right"),
        "negate": ("tensor",), "exp": ("tensor",), "log": ("tensor",),
        "sqrt": ("tensor",), "sum": ("tensor", "axis", "keepdims"),
        "mean": ("tensor", "axis", "keepdims"), "dot": ("left", "right"),
        "matmul": ("left", "right"), "batched_matmul": ("left", "right"),
        "reshape": ("tensor", "shape"), "flatten": ("tensor", "start_dim", "end_dim"),
        "permute": ("tensor", "dims"), "transpose": ("tensor", "dim0", "dim1"),
        "squeeze": ("tensor", "axis"), "unsqueeze": ("tensor", "axis"),
        "broadcast_to": ("tensor", "shape"), "slice_tensor": ("tensor", "key"),
        "gather": ("tensor", "indices", "axis"), "permute_view": ("tensor", "dims"),
        "slice_view": ("tensor", "key"), "broadcast_to_view": ("tensor", "shape"),
        "jvp": ("output", "primals", "tangents", "create_graph"),
        "serialize_tensor": ("tensor",), "deserialize_tensor": ("data", "engine"),
    }
    for name, parameters in expected.items():
        assert tuple(signature(_objects()[name]).parameters) == parameters, name


def test_stable_api_defaults_and_keyword_only_parameters_are_frozen():
    defaults = {
        "TensorEngine.tensor": {"requires_grad": False, "dtype": dtype.DType.FLOAT64},
        "sum": {"axis": None, "keepdims": False}, "mean": {"axis": None, "keepdims": False},
        "flatten": {"start_dim": 0, "end_dim": -1}, "transpose": {"dim0": 0, "dim1": 1},
        "squeeze": {"axis": None}, "gather": {"axis": 0},
        "jvp": {"create_graph": False}, "deserialize_tensor": {"engine": None},
    }
    keyword_only = {
        "TensorEngine.tensor": ("requires_grad", "dtype"), "sum": ("keepdims",),
        "mean": ("keepdims",), "jvp": ("create_graph",),
        "deserialize_tensor": ("engine",),
    }
    objects = _objects()
    for name in set(defaults) | set(keyword_only):
        parameters = signature(objects[name]).parameters
        actual_defaults = {
            parameter.name: parameter.default for parameter in parameters.values()
            if parameter.default is not Parameter.empty
        }
        assert actual_defaults == defaults.get(name, {}), name
        actual_keyword_only = tuple(
            parameter.name for parameter in parameters.values()
            if parameter.kind is Parameter.KEYWORD_ONLY
        )
        assert actual_keyword_only == keyword_only.get(name, ()), name


def test_advanced_public_modules_remain_importable():
    from rid import distributed, governance, training
    assert distributed and governance and training
