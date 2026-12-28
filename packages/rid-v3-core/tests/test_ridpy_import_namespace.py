"""Public import namespace regression tests."""

def test_ridpy_exposes_stable_top_level_api():
    import ridpy

    assert ridpy.TensorEngine
    assert ridpy.Tensor
    assert ridpy.DType
    assert callable(ridpy.add)
    assert callable(ridpy.sum)


def test_ridpy_exposes_experimental_submodules():
    import ridpy.autograd
    import ridpy.nn
    import ridpy.optim

    assert ridpy.autograd
    assert ridpy.nn
    assert ridpy.optim
