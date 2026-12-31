from __future__ import annotations

import hashlib
from email.parser import Parser
import json
import sys
import zipfile
from pathlib import Path



def _sha256(component: dict, label: str) -> str:
    hashes = component.get("hashes")
    if not isinstance(hashes, list) or len(hashes) != 1:
        raise SystemExit(f"{label}: expected exactly one SHA-256 hash")
    item = hashes[0]
    if not isinstance(item, dict) or item.get("alg") != "SHA-256":
        raise SystemExit(f"{label}: hash algorithm must be SHA-256")
    digest = item.get("content")
    if not isinstance(digest, str) or len(digest) != 64:
        raise SystemExit(f"{label}: malformed SHA-256 digest")
    try:
        int(digest, 16)
    except ValueError as exc:
        raise SystemExit(f"{label}: malformed SHA-256 digest") from exc
    return digest.lower()


def verify(dist: Path) -> None:
    try:
        bom = json.loads((dist / "ridpy.cdx.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SystemExit(f"cannot read CycloneDX SBOM: {exc}") from exc
    if not isinstance(bom, dict) or bom.get("bomFormat") != "CycloneDX" or bom.get("specVersion") != "1.5":
        raise SystemExit("SBOM must be CycloneDX 1.5")
    if bom.get("version") != 1:
        raise SystemExit("unexpected CycloneDX BOM version")

    components = bom.get("components")
    if not isinstance(components, list):
        raise SystemExit("SBOM components must be an array")
    artifact_map: dict[str, dict] = {}
    member_map: dict[tuple[str, str], dict] = {}
    for component in components:
        if not isinstance(component, dict) or not isinstance(component.get("name"), str):
            raise SystemExit("SBOM contains a malformed component")
        properties = component.get("properties", [])
        if not isinstance(properties, list) or any(
            not isinstance(prop, dict)
            or not isinstance(prop.get("name"), str)
            or not isinstance(prop.get("value"), str)
            for prop in properties
        ):
            raise SystemExit(f"malformed properties for component {component['name']}")
        if any(
            prop.get("name") in {"rid:artifact-role", "rid:artifact-member"}
            and component.get("type") != "file"
            for prop in properties
        ):
            raise SystemExit(f"artifact components must have type 'file': {component['name']}")
        role_properties = [p for p in properties if p.get("name") in {"rid:artifact-role", "rid:artifact-member"}]
        role_names = [p["name"] for p in role_properties]
        if len(role_names) != len(set(role_names)):
            raise SystemExit(f"duplicate artifact role properties for component {component['name']}")
        roles = {p["name"]: p.get("value") for p in role_properties}
        if "rid:artifact-role" in roles:
            name = component["name"]
            if roles["rid:artifact-role"] != "built-distribution" or name in artifact_map:
                raise SystemExit(f"duplicate or invalid artifact component: {name}")
            artifact_map[name] = component
        if "rid:artifact-member" in roles:
            artifact_name = roles["rid:artifact-member"]
            key = (artifact_name, component["name"])
            if not isinstance(artifact_name, str) or key in member_map:
                raise SystemExit(f"duplicate or invalid artifact-member component: {key}")
            member_map[key] = component

    artifacts = sorted([*dist.glob("*.whl"), *dist.glob("*.tar.gz")])
    if len(artifacts) != 2 or {p.name for p in artifacts} != set(artifact_map):
        raise SystemExit("SBOM artifact inventory mismatch")
    for path in artifacts:
        expected = _sha256(artifact_map[path.name], f"artifact {path.name}")
        if expected != hashlib.sha256(path.read_bytes()).hexdigest():
            raise SystemExit(f"artifact hash mismatch: {path.name}")

    wheels = [p for p in artifacts if p.suffix == ".whl"]
    if len(wheels) != 1:
        raise SystemExit("expected exactly one wheel")
    wheel = wheels[0]
    with zipfile.ZipFile(wheel) as archive:
        metadata_files = [name for name in archive.namelist() if name.endswith(".dist-info/METADATA")]
        if len(metadata_files) != 1:
            raise SystemExit("wheel must contain exactly one dist-info/METADATA file")
        package_metadata = Parser().parsestr(archive.read(metadata_files[0]).decode("utf-8"))
    if package_metadata.get("Name", "").lower().replace("_", "-") != "ridpy":
        raise SystemExit("wheel metadata has an unexpected distribution name")
    package_version = package_metadata.get("Version")
    if not package_version:
        raise SystemExit("wheel metadata is missing its package version")
    root_ref = f"pkg:pypi/ridpy@{package_version}"
    metadata = bom.get("metadata")
    root = metadata.get("component") if isinstance(metadata, dict) else None
    if (not isinstance(root, dict) or root.get("name") != "ridpy"
            or root.get("version") != package_version
            or root.get("bom-ref") != root_ref or root.get("purl") != root_ref):
        raise SystemExit("CycloneDX root component reference is missing or inconsistent")
    if any(artifact_name != wheel.name for artifact_name, _ in member_map):
        raise SystemExit("wheel-member inventory mismatch")
    with zipfile.ZipFile(wheel) as archive:
        archive_names = archive.namelist()
        if len(archive_names) != len(set(archive_names)):
            raise SystemExit("wheel contains duplicate ZIP member names")
        names = {n for n in archive_names if n.startswith("rid_v3/")}
        expected_keys = {(wheel.name, name) for name in names}
        actual_keys = {key for key in member_map if key[0] == wheel.name}
        if actual_keys != expected_keys:
            raise SystemExit("SBOM wheel-member inventory mismatch")
        for name in names:
            component = member_map[(wheel.name, name)]
            expected = _sha256(component, f"wheel member {name}")
            if expected != hashlib.sha256(archive.read(name)).hexdigest():
                raise SystemExit(f"wheel member hash mismatch: {name}")

    optional_requirements = package_metadata.get_all("Requires-Dist") or []
    optional_extras = package_metadata.get_all("Provides-Extra") or []
    if optional_requirements != ['wasmtime>=30.0.0; extra == "wasm"'] or optional_extras != ["wasm"]:
        raise SystemExit("wheel optional dependency metadata is inconsistent")
    optional_components = [
        component for component in components
        if component.get("scope") == "optional"
    ]
    if len(optional_components) != 1:
        raise SystemExit("SBOM must contain exactly one optional runtime component")
    optional = optional_components[0]
    optional_ref = optional.get("purl")
    if (optional.get("name") != "wasmtime" or not optional.get("version")
            or optional.get("bom-ref") != optional_ref
            or not isinstance(optional_ref, str)
            or optional.get("properties") is None):
        raise SystemExit("SBOM optional Wasmtime component is malformed")
    dependencies = bom.get("dependencies")
    if dependencies != [{"ref": root_ref, "dependsOn": [optional_ref]}]:
        raise SystemExit("unexpected optional dependency graph")
    properties = metadata.get("properties", [])
    if not isinstance(properties, list) or any(
        not isinstance(prop, dict)
        or not isinstance(prop.get("name"), str)
        or not isinstance(prop.get("value"), str)
        for prop in properties
    ):
        raise SystemExit("SBOM metadata properties must be well-formed objects")
    property_names = [p["name"] for p in properties]
    if len(property_names) != len(set(property_names)):
        raise SystemExit("SBOM metadata contains duplicate property names")
    property_map = {p["name"]: p["value"] for p in properties}
    if (property_map.get("rid:runtime-dependencies") != "none"
            or property_map.get("rid:optional-dependencies") != "wasm:wasmtime>=30.0.0"):
        raise SystemExit("SBOM runtime/optional dependency declaration is inconsistent")
    print("CycloneDX SBOM structure, artifact/member hashes and optional Wasmtime dependency graph verified")


def main() -> None:
    verify(Path(sys.argv[1] if len(sys.argv) > 1 else "dist"))


if __name__ == "__main__":
    main()
