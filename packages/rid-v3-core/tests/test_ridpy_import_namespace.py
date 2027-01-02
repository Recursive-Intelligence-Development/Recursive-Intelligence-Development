"""Public RID namespace and RIDPy version-manager compatibility tests."""

def test_public_rid_modules_are_importable():
    import rid.autograd
    import rid.nn
    import rid.optim
    import rid.ops
    import rid.tensor

    assert callable(rid.autograd.no_grad)
    assert rid.nn.Linear
    assert rid.optim.AdamW
    assert rid.tensor.TensorEngine


def test_ridpy_version_manager_retains_public_facade():
    import ridpy

    assert ridpy.__version__ == "3.3.0"
    assert ridpy.TensorEngine
    assert ridpy.Tensor
    assert ridpy.DType
    assert callable(ridpy.add)


def test_ridpy_compatibility_submodule_aliases_resolve_to_rid():
    import rid.autograd
    import ridpy.autograd

    assert ridpy.autograd is rid.autograd
