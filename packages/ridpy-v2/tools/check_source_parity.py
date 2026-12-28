from __future__ import annotations

import subprocess
import sys
try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = ROOT.parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
SOURCE_COMMIT = PROJECT["tool"]["ridpy_v2"]["source_commit"]
SOURCE_PREFIX = "src/rid/"
PACKAGE_PREFIX = "packages/ridpy-v2/src/rid/"


def git(*args: str) -> bytes:
    return subprocess.run(
        ["git", *args],
        cwd=REPOSITORY,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout


def main() -> None:
    listing = git("ls-tree", "-r", "--name-only", SOURCE_COMMIT, SOURCE_PREFIX)
    source_paths = {
        item.decode("utf-8")
        for item in listing.splitlines()
        if item.endswith(b".py")
    }
    package_paths = {
        path.relative_to(REPOSITORY).as_posix()
        for path in (ROOT / "src" / "rid").rglob("*.py")
    }
    expected_package_paths = {
        PACKAGE_PREFIX + path[len(SOURCE_PREFIX):]
        for path in source_paths
    }
    missing = sorted(expected_package_paths - package_paths)
    extra = sorted(package_paths - expected_package_paths)
    mismatched = []
    for source_path in sorted(source_paths):
        package_path = PACKAGE_PREFIX + source_path[len(SOURCE_PREFIX):]
        original = git("show", f"{SOURCE_COMMIT}:{source_path}")
        packaged = (REPOSITORY / package_path).read_bytes()
        if original != packaged:
            mismatched.append(package_path)
    if missing or extra or mismatched:
        print("V2 source parity failed", file=sys.stderr)
        for label, values in (("missing", missing), ("extra", extra), ("mismatched", mismatched)):
            for value in values:
                print(f"{label}: {value}", file=sys.stderr)
        raise SystemExit(1)
    print(f"V2 source parity passed: {len(source_paths)} Python files match {SOURCE_COMMIT}")


if __name__ == "__main__":
    main()
