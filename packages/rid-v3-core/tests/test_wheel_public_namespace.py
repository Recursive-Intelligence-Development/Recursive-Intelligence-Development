"""Build and install the wheel in an isolated environment, then import public APIs."""
from pathlib import Path
import subprocess
import sys
import venv
import zipfile


def test_built_wheel_installs_public_rid_namespace(tmp_path):
    package_root = Path(__file__).resolve().parents[1]
    wheelhouse = tmp_path / "wheelhouse"
    wheelhouse.mkdir()
    subprocess.run(
        [
            sys.executable, "-m", "pip", "wheel", "--no-deps",
            "--no-build-isolation", "--wheel-dir", str(wheelhouse), ".",
        ],
        cwd=package_root,
        check=True,
        capture_output=True,
        text=True,
    )
    wheels = list(wheelhouse.glob("ridpy-*.whl"))
    assert len(wheels) == 1
    with zipfile.ZipFile(wheels[0]) as archive:
        names = set(archive.namelist())
    required = {
        "rid/nn.py", "rid/tensor.py", "rid/autograd.py", "rid/optim.py",
        "rid/ops.py", "rid/linalg.py", "rid/cognition/__init__.py",
        "ridpy/__init__.py", "ridpy_v3_provider.py",
    }
    assert required <= names
    assert not any(name.startswith("rid_v3/") for name in names)

    environment = tmp_path / "venv"
    venv.EnvBuilder(with_pip=True).create(environment)
    python = environment / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    subprocess.run(
        [str(python), "-m", "pip", "install", "--no-deps", str(wheels[0])],
        check=True,
        capture_output=True,
        text=True,
    )
    code = (
        "from rid.nn import Linear, Module; "
        "from rid.tensor import TensorEngine; "
        "from rid.autograd import no_grad; "
        "from rid.optim import AdamW; "
        "import rid.ops, rid.linalg, rid.cognition; "
        "import ridpy; "
        "assert Linear and Module and TensorEngine and no_grad and AdamW; "
        "assert ridpy.__version__ == '3.2.0'"
    )
    subprocess.run(
        [str(python), "-c", code],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
    )
