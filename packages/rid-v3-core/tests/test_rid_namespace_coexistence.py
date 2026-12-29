"""Regression tests for V2/V3 shared-namespace installation semantics."""
import os
from pathlib import Path
import subprocess
import sys


def _run_import(tmp_path: Path, *, with_v2: bool) -> subprocess.CompletedProcess[str]:
    v3 = tmp_path / "v3"
    rid = v3 / "rid"
    rid.mkdir(parents=True)
    (rid / "tools.py").write_text("V3_TOOL_API = 'available'\n", encoding="utf-8")
    paths = [str(v3)]
    if with_v2:
        v2 = tmp_path / "v2"
        legacy_rid = v2 / "rid"
        legacy_rid.mkdir(parents=True)
        (legacy_rid / "__init__.py").write_text("__version__ = '2.0.0'\n", encoding="utf-8")
        paths.insert(0, str(v2))
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(paths)
    return subprocess.run(
        [
            sys.executable,
            "-c",
            "import rid; from rid.tools import V3_TOOL_API; "
            "print(getattr(rid, '__version__', 'namespace')); print(V3_TOOL_API)",
        ],
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )


def test_v2_initializer_and_v3_tools_coexist(tmp_path):
    result = _run_import(tmp_path, with_v2=True)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["2.0.0", "available"]


def test_v3_tools_import_without_v2_initializer(tmp_path):
    result = _run_import(tmp_path, with_v2=False)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["namespace", "available"]
