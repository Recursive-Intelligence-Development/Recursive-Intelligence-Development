from __future__ import annotations

import hashlib
import importlib.metadata
import json
import re
import sys
import zipfile
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib

ROOT = Path(__file__).resolve().parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
VERSION = PROJECT["version"]
ROOT_REF = f"pkg:pypi/ridpy@{VERSION}"
dist = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
artifacts = sorted([*dist.glob("*.whl"), *dist.glob("*.tar.gz")])
if len(artifacts) != 2:
    raise SystemExit("expected one wheel and one sdist")
freeze = ROOT / "build-dependencies.txt"
if not freeze.is_file():
    raise SystemExit("missing pip freeze evidence")

components = []
for path in artifacts:
    components.append({
        "type": "file", "name": path.name,
        "hashes": [{"alg": "SHA-256", "content": hashlib.sha256(path.read_bytes()).hexdigest()}],
        "properties": [{"name": "rid:artifact-role", "value": "built-distribution"}],
    })
wheel = next(path for path in artifacts if path.suffix == ".whl")
with zipfile.ZipFile(wheel) as archive:
    for name in sorted(n for n in archive.namelist() if n.startswith("rid_v3/")):
        components.append({
            "type": "file", "name": name,
            "hashes": [{"alg": "SHA-256", "content": hashlib.sha256(archive.read(name)).hexdigest()}],
            "properties": [{"name": "rid:artifact-member", "value": wheel.name}],
        })

optional_components = []
optional_names = set()
for extra, requirements in sorted(PROJECT.get("optional-dependencies", {}).items()):
    for requirement in requirements:
        name = re.split(r"[<>=!~; ]", requirement, maxsplit=1)[0].lower().replace("_", "-")
        version = importlib.metadata.version(name)
        ref = f"pkg:pypi/{name}@{version}"
        optional_names.add(name)
        optional_components.append(ref)
        components.append({
            "type": "library", "name": name, "version": version,
            "purl": ref, "bom-ref": ref, "scope": "optional",
            "properties": [
                {"name": "rid:dependency-scope", "value": "optional"},
                {"name": "rid:extra", "value": extra},
                {"name": "rid:declared-requirement", "value": requirement},
            ],
        })

for line in freeze.read_text(encoding="utf-8").splitlines():
    if "==" in line and not line.startswith("#"):
        name, version = line.split("==", 1)
        normalized = name.lower().replace("_", "-")
        if normalized in optional_names:
            continue
        components.append({
            "type": "library", "name": normalized, "version": version,
            "scope": "excluded",
            "properties": [{"name": "rid:dependency-scope", "value": "build-environment-only"}],
        })

optional_description = ";".join(
    f"{extra}:{requirement}"
    for extra, requirements in sorted(PROJECT.get("optional-dependencies", {}).items())
    for requirement in requirements
) or "none"
bom = {
    "bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1,
    "metadata": {
        "component": {"type": "library", "name": "ridpy", "version": VERSION,
                      "purl": ROOT_REF, "bom-ref": ROOT_REF},
        "properties": [
            {"name": "rid:runtime-dependencies", "value": "none"},
            {"name": "rid:optional-dependencies", "value": optional_description},
        ],
    },
    "components": components,
    "dependencies": [{"ref": ROOT_REF, "dependsOn": optional_components}],
}
(dist / "ridpy.cdx.json").write_text(json.dumps(bom, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(f"wrote CycloneDX SBOM for {len(artifacts)} distributions, {len(components)} components and {len(optional_components)} optional dependencies")
