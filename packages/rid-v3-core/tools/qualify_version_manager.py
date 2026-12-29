"""Installed-wheel integration qualification for RIDPy's version dispatcher."""
from __future__ import annotations

import subprocess
import sys


def run(source: str) -> None:
    subprocess.run([sys.executable, "-I", "-c", source], check=True)


def main() -> None:
    run("""
import ridpy
assert ridpy.__version__ == "3.1.0", ridpy.__version__
try:
    ridpy.use("9.9.9")
except ridpy.VersionNotInstalledError:
    pass
else:
    raise AssertionError("missing version did not fail")
assert ridpy.__version__ == "3.1.0"
try:
    ridpy.use("3.1.0rc1")
except ValueError:
    pass
else:
    raise AssertionError("prerelease selection was accepted")
from ridpy import Tensor, TensorEngine\nfrom ridpy.tools import ToolRegistry, ToolSpec\nregistry = ToolRegistry()\nregistry.register(ToolSpec("ping", lambda: "pong"))\nassert registry.execute({"function": {"name": "ping", "arguments": "{}"}}).output == "pong"
assert Tensor is not None and TensorEngine is not None
""")

    run("""
import ridpy
assert ridpy.__version__ == "3.1.0"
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
assert ridpy.__version__ == "3.1.0"
try:
    ridpy.use("2.0.0")
except ridpy.VersionSelectionLockedError:
    pass
else:
    raise AssertionError("switch after API use was allowed")
""")

    run("""
from importlib import metadata
from importlib.metadata import EntryPoint
class OnlyV3:
    def select(self, **kwargs):
        return [EntryPoint(name="3.1.0", value="ridpy_v3_provider", group="ridpy.versions")]
metadata.entry_points = lambda: OnlyV3()
import ridpy
assert ridpy.__version__ == "3.1.0"
try:
    ridpy.use("2.0.0")
except ridpy.VersionNotInstalledError:
    pass
else:
    raise AssertionError("uninstalled V2 provider was accepted")
""")

    run("""
from importlib import metadata
class Empty:
    def select(self, **kwargs):
        return []
metadata.entry_points = lambda: Empty()
try:
    import ridpy
except Exception as exc:
    assert type(exc).__name__ == "NoInstalledVersionError", type(exc).__name__
else:
    raise AssertionError("import succeeded without an installed provider")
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

    run("""
import ridpy
assert ridpy.__version__ == "3.1.0"
assert not hasattr(ridpy, "ridpy_attribute_that_does_not_exist")
ridpy.use("2.0.0")
assert ridpy.__version__ == "2.0.0"
""")

    run("""
from importlib import metadata
from importlib.metadata import EntryPoint
class DuplicateProviders:
    def select(self, **kwargs):
        return [
            EntryPoint(name="3.1.0", value="ridpy_v3_provider", group="ridpy.versions"),
            EntryPoint(name="3.1.0", value="rid", group="ridpy.versions"),
        ]
metadata.entry_points = lambda: DuplicateProviders()
try:
    import ridpy
except Exception as exc:
    assert type(exc).__name__ == "ProviderRegistrationError", type(exc).__name__
else:
    raise AssertionError("duplicate provider registrations were accepted")
""")

    run("""
from importlib import metadata
from importlib.metadata import EntryPoint
class MismatchedProvider:
    def select(self, **kwargs):
        return [EntryPoint(name="3.1.0", value="rid", group="ridpy.versions")]
metadata.entry_points = lambda: MismatchedProvider()
try:
    import ridpy
except Exception as exc:
    assert type(exc).__name__ == "ProviderRegistrationError", type(exc).__name__
else:
    raise AssertionError("provider version metadata mismatch was accepted")
""")

    print("RIDPy V2/V3 installed-wheel coexistence and version-selection checks passed")


if __name__ == "__main__":
    main()
