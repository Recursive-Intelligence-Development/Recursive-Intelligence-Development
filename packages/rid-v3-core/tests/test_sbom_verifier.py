from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT_REF = "pkg:pypi/ridpy@3.0.0"
TOOL = Path(__file__).parents[1] / "tools" / "verify_sbom.py"


def _digest(data: bytes) -> dict:
    return {"alg": "SHA-256", "content": hashlib.sha256(data).hexdigest()}


def _fixture(tmp_path: Path, version: str = "3.0.0") -> tuple[Path, dict]:
    dist = tmp_path / "dist"
    dist.mkdir()
    wheel = dist / f"ridpy-{version}-py3-none-any.whl"
    member = b'"""test package"""\n'
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("rid_v3/__init__.py", member)
        archive.writestr(f"ridpy-{version}.dist-info/METADATA", f'Name: ridpy\nVersion: {version}\nRequires-Dist: wasmtime>=30.0.0; extra == "wasm"\nProvides-Extra: wasm\n')
    sdist = dist / f"ridpy-{version}.tar.gz"
    with tarfile.open(sdist, "w:gz") as archive:
        import io
        data = b"sdist fixture"
        info = tarfile.TarInfo(f"ridpy-{version}/PKG-INFO")
        info.size = len(data)
        archive.addfile(info, io.BytesIO(data))

    artifacts = []
    for artifact in (wheel, sdist):
        artifacts.append({
            "type": "file",
            "name": artifact.name,
            "hashes": [_digest(artifact.read_bytes())],
            "properties": [{"name": "rid:artifact-role", "value": "built-distribution"}],
        })
    artifacts.append({
        "type": "file",
        "name": "rid_v3/__init__.py",
        "hashes": [_digest(member)],
        "properties": [{"name": "rid:artifact-member", "value": wheel.name}],
    })
    optional_ref = "pkg:pypi/wasmtime@30.0.0"
    artifacts.append({
        "type": "library", "name": "wasmtime", "version": "30.0.0",
        "purl": optional_ref, "bom-ref": optional_ref, "scope": "optional",
        "properties": [
            {"name": "rid:dependency-scope", "value": "optional"},
            {"name": "rid:extra", "value": "wasm"},
            {"name": "rid:declared-requirement", "value": "wasmtime>=30.0.0"},
        ],
    })
    bom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "component": {"type": "library", "name": "ridpy", "version": version, "purl": f"pkg:pypi/ridpy@{version}", "bom-ref": f"pkg:pypi/ridpy@{version}"},
            "properties": [
                {"name": "rid:runtime-dependencies", "value": "none"},
                {"name": "rid:optional-dependencies", "value": "wasm:wasmtime>=30.0.0"},
            ],
        },
        "components": artifacts,
        "dependencies": [{"ref": f"pkg:pypi/ridpy@{version}", "dependsOn": [optional_ref]}],
    }
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    return dist, bom


def _run(dist: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(TOOL), str(dist)],
        text=True,
        capture_output=True,
        check=False,
    )


def test_sbom_verifier_accepts_valid_artifact_and_member_hashes(tmp_path):
    dist, _ = _fixture(tmp_path)
    result = _run(dist)
    assert result.returncode == 0, result.stderr


def test_sbom_verifier_rejects_duplicate_artifact_components(tmp_path):
    dist, bom = _fixture(tmp_path)
    bom["components"].append(dict(bom["components"][0]))
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    result = _run(dist)
    assert result.returncode != 0
    assert "duplicate or invalid artifact component" in result.stderr


def test_sbom_verifier_requires_sha256_not_just_a_matching_digest(tmp_path):
    dist, bom = _fixture(tmp_path)
    bom["components"][0]["hashes"] = [{"alg": "MD5", "content": "0" * 64}]
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    result = _run(dist)
    assert result.returncode != 0
    assert "hash algorithm must be SHA-256" in result.stderr


def test_sbom_verifier_rejects_runtime_dependency_edges(tmp_path):
    dist, bom = _fixture(tmp_path)
    bom["dependencies"] = [{"ref": ROOT_REF, "dependsOn": ["pkg:pypi:numpy@1"]}]
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    result = _run(dist)
    assert result.returncode != 0
    assert "unexpected optional dependency graph" in result.stderr

def test_sbom_verifier_rejects_inconsistent_root_component_identity(tmp_path):
    dist, bom = _fixture(tmp_path)
    bom["metadata"]["component"]["purl"] = "pkg:pypi/other@3.0.0"
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    result = _run(dist)
    assert result.returncode != 0
    assert "root component reference is missing or inconsistent" in result.stderr


def test_sbom_verifier_rejects_malformed_sha256_hex(tmp_path):
    dist, bom = _fixture(tmp_path)
    bom["components"][0]["hashes"] = [{"alg": "SHA-256", "content": "z" * 64}]
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    result = _run(dist)
    assert result.returncode != 0
    assert "malformed SHA-256 digest" in result.stderr


def test_sbom_verifier_rejects_wheel_member_inventory_gap(tmp_path):
    dist, bom = _fixture(tmp_path)
    bom["components"] = [
        item for item in bom["components"]
        if not any(
            isinstance(prop, dict)
            and prop.get("name") == "rid:artifact-member"
            and prop.get("value") == "ridpy-3.0.0-py3-none-any.whl"
            for prop in item.get("properties", [])
        )
    ]
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    result = _run(dist)
    assert result.returncode != 0
    assert "wheel-member inventory mismatch" in result.stderr


def test_sbom_verifier_rejects_artifact_byte_tampering(tmp_path):
    dist, bom = _fixture(tmp_path)
    wheel = dist / "ridpy-3.0.0-py3-none-any.whl"
    wheel.write_bytes(wheel.read_bytes() + b"tampered")
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    result = _run(dist)
    assert result.returncode != 0
    assert "artifact hash mismatch" in result.stderr


def test_sbom_verifier_rejects_duplicate_wheel_member_records(tmp_path):
    dist, bom = _fixture(tmp_path)
    member = next(
        item for item in bom["components"]
        if any(
            isinstance(prop, dict) and prop.get("name") == "rid:artifact-member"
            for prop in item.get("properties", [])
        )
    )
    bom["components"].append(dict(member))
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    result = _run(dist)
    assert result.returncode != 0
    assert "duplicate or invalid artifact-member component" in result.stderr


def test_sbom_verifier_rejects_duplicate_artifact_role_properties(tmp_path):
    dist, bom = _fixture(tmp_path)
    component = bom["components"][0]
    component["properties"].append({"name": "rid:artifact-role", "value": "built-distribution"})
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    result = _run(dist)
    assert result.returncode != 0
    assert "duplicate artifact role properties" in result.stderr


def test_sbom_verifier_rejects_duplicate_metadata_properties(tmp_path):
    dist, bom = _fixture(tmp_path)
    bom["metadata"]["properties"].append({"name": "rid:runtime-dependencies", "value": "none"})
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    result = _run(dist)
    assert result.returncode != 0
    assert "duplicate property names" in result.stderr


def test_sbom_verifier_rejects_duplicate_wheel_zip_member_names(tmp_path):
    import io

    dist, bom = _fixture(tmp_path)
    wheel = dist / "ridpy-3.0.0-py3-none-any.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("rid_v3/__init__.py", b'"""test package"""\n')
        archive.writestr("rid_v3/__init__.py", b"tampered duplicate\n")
        archive.writestr("ridpy-3.0.0.dist-info/METADATA", 'Name: ridpy\nVersion: 3.0.0\nRequires-Dist: wasmtime>=30.0.0; extra == "wasm"\nProvides-Extra: wasm\n')
    wheel_component = next(
        item for item in bom["components"]
        if any(
            isinstance(prop, dict)
            and prop.get("name") == "rid:artifact-role"
            for prop in item.get("properties", [])
        )
        and item["name"] == wheel.name
    )
    wheel_component["hashes"] = [_digest(wheel.read_bytes())]
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    result = _run(dist)
    assert result.returncode != 0
    assert "duplicate ZIP member names" in result.stderr

def test_sbom_verifier_rejects_member_records_for_unknown_artifacts(tmp_path):
    dist, bom = _fixture(tmp_path)
    bom["components"].append({
        "type": "file",
        "name": "untracked.txt",
        "hashes": [_digest(b"untracked")],
        "properties": [{
            "name": "rid:artifact-member",
            "value": "ridpy-3.0.0.tar.gz",
        }],
    })
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    result = _run(dist)
    assert result.returncode != 0
    assert "wheel-member inventory mismatch" in result.stderr

def test_sbom_verifier_rejects_malformed_component_properties(tmp_path):
    dist, bom = _fixture(tmp_path)
    bom["components"][0]["properties"].append("not-a-property-object")
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    result = _run(dist)
    assert result.returncode != 0
    assert "malformed properties" in result.stderr


def test_sbom_verifier_rejects_non_file_artifact_components(tmp_path):
    dist, bom = _fixture(tmp_path)
    bom["components"][0]["type"] = "library"
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    result = _run(dist)
    assert result.returncode != 0
    assert "artifact components must have type 'file'" in result.stderr


def test_sbom_verifier_rejects_malformed_metadata_properties(tmp_path):
    dist, bom = _fixture(tmp_path)
    bom["metadata"]["properties"].append({"name": "rid:extra"})
    (dist / "ridpy.cdx.json").write_text(json.dumps(bom), encoding="utf-8")
    result = _run(dist)
    assert result.returncode != 0
    assert "metadata properties must be well-formed objects" in result.stderr


def test_sbom_verifier_accepts_future_rid_v3_major_version(tmp_path):
    dist, _ = _fixture(tmp_path, version="3.0.1")
    result = _run(dist)
    assert result.returncode == 0, result.stderr
