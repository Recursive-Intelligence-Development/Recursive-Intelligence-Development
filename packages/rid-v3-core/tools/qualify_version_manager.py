"""Installed-wheel integration qualification for RIDPy's version dispatcher."""
from __future__ import annotations

import subprocess
import sys


def run(source: str) -> None:
    subprocess.run([sys.executable, "-I", "-c", source], check=True)


def main() -> None:
    run("""
import ridpy
assert ridpy.__version__ == "3.0.0", ridpy.__version__
from ridpy import Tensor, TensorEngine
assert Tensor is not None and TensorEngine is not None
try:
    ridpy.use("9.9.9")
except ridpy.VersionNotInstalledError:
    pass
else:
    raise AssertionError("missing version did not fail")
assert ridpy.__version__ == "3.0.0"
""")

    run("""
import ridpy
assert ridpy.__version__ == "3.0.0"
ridpy.use("2.0.0")
assert ridpy.__version__ == "2.0.0"
from ridpy import FewShotRegressionTask, evaluate_few_shot_regression
import ridpy.adapt
assert ridpy.adapt.FewShotRegressionTask is FewShotRegressionTask
assert callable(evaluate_few_shot_regression)
""")

    run("""
import ridpy
from ridpy import Tensor
assert ridpy.__version__ == "3.0.0"
try:
    ridpy.use("2.0.0")
except ridpy.VersionSelectionLockedError:
    pass
else:
    raise AssertionError("switch after API use was allowed")
""")

    run("""
import ridpy.tensor
import ridpy
try:
    ridpy.use("2.0.0")
except ridpy.VersionSelectionLockedError:
    pass
else:
    raise AssertionError("switch after submodule import was allowed")
""")
    print("RIDPy V2/V3 installed-wheel coexistence and version-selection checks passed")


if __name__ == "__main__":
    main()
