from __future__ import annotations
import json
try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 build tooling
    import tomli as tomllib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
VERSION=tomllib.loads((ROOT/"pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
files=sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/"src"/"rid_v3").rglob("*.py"))
report={"distribution":"rid-v3-core","version":VERSION,"declared_license":"Apache-2.0","license_file":"LICENSE","runtime_dependencies":[],"vendored_third_party_code":[],"package_source_files":files,"scope_note":"Static package inventory; not a legal opinion or a substitute for contributor/provenance review."}
(ROOT/"license-inventory.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
print(f"license inventory written for {len(files)} package modules")
