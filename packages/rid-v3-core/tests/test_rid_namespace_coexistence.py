"""Regression tests for V2/V3 shared-namespace installation semantics."""
import os
from pathlib import Path
import subprocess
import sys


def _run_import(tmp_path: Path, *, with_v2: bool) -> subprocess.CompletedProcess[str]:
    # Independently built distributions install into the same site-packages/rid directory.
    site_packages = tmp_path / "site-packages"
    rid = site_packages / "rid"
    rid.mkdir(parents=True)
    (rid / "tools.py").write_text("V3_TOOL_API = 'available'" + chr(10), encoding="utf-8")
    (rid / "cognition.py").write_text("COGNITION_API = 'available'" + chr(10), encoding="utf-8")
    if with_v2:
        (rid / "__init__.py").write_text("__version__ = '2.0.0'" + chr(10), encoding="utf-8")
    env = dict(os.environ)
    env["PYTHONPATH"] = str(site_packages)
    return subprocess.run(
        [
            sys.executable,
            "-c",
            "import rid; from rid.tools import V3_TOOL_API; "
            "from rid.cognition import COGNITION_API; "
            "print(getattr(rid, '__version__', 'namespace')); "
            "print(V3_TOOL_API); print(COGNITION_API)",
        ],
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )


def test_v2_initializer_and_v3_tools_and_cognition_coexist(tmp_path):
    result = _run_import(tmp_path, with_v2=True)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["2.0.0", "available", "available"]


def test_v3_tools_and_cognition_import_without_v2_initializer(tmp_path):
    result = _run_import(tmp_path, with_v2=False)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["namespace", "available", "available"]
