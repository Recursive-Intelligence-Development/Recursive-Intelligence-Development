"""RIDPy 3.1.0 release tree and policy audit."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

try:
    from audit_artifacts import PACKAGE_FILES, PUBLIC_RID_FILES
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from audit_artifacts import PACKAGE_FILES, PUBLIC_RID_FILES


def _project_section(source: str) -> str:
    match = re.search(r"(?ms)^\[project\]\s*(.*?)(?=^\[|\Z)", source)
    if not match:
        raise ValueError("missing [project] metadata section")
    return match.group(1)


def _field(section: str, name: str) -> str:
    match = re.search(rf'(?m)^{re.escape(name)}\s*=\s*"([^"]+)"', section)
    if not match:
        raise ValueError(f"missing project field: {name}")
    return match.group(1)


def audit_release_tree(root: Path) -> dict:
    root = Path(root).resolve()
    package = root / "packages" / "rid-v3-core"
    package_source = package / "pyproject.toml"
    if not package_source.is_file():
        raise ValueError("isolated V3 package pyproject.toml is required")
    package_text = package_source.read_text(encoding="utf-8")
    package_project = _project_section(package_text)

    checks = {
        "v3_distribution_name": _field(package_project, "name") == "ridpy",
        "v3_version_policy": bool(re.fullmatch(r"3\.\d+\.\d+", _field(package_project, "version"))),
        "v3_python_floor": _field(package_project, "requires-python") == ">=3.10",
        "v3_has_no_mandatory_runtime_dependencies": not re.search(r"(?m)^dependencies\s*=", package_project),
        "legacy_root_python_manifest_absent": not (root / "pyproject.toml").exists(),
        "legacy_root_manifest_absent": not (root / "MANIFEST.in").exists(),
        "namespace_coexistence_regression_tests_present": (package / "tests" / "test_rid_namespace_coexistence.py").is_file(),
        "public_rid_tools_namespace_present": (
            (package / "src" / "rid" / "tools.py").is_file()
            and (package / "src" / "rid" / "cognition" / "__init__.py").is_file()
            and not (package / "src" / "rid" / "__init__.py").exists()
        ),
        "namespace_package_discovery_enabled": bool(re.search(
            r"(?ms)^\[tool\.setuptools\.packages\.find\].*?^namespaces\s*=\s*true\s*$",
            package_text,
        )),
        "legacy_pypi_publisher_absent": not (root / ".github" / "workflows" / "pypi-publish.yml").exists(),
        "stable_v3_publisher_present": (root / ".github" / "workflows" / "rid-v3-stable-publish.yml").is_file(),
        "experimental_v3_publisher_name_absent": not (root / ".github" / "workflows" / "rid-v3-experimental-publish.yml").exists(),
        "legacy_v2_specs_absent": not (root / "spec" / "v2").exists(),
        "legacy_rust_workspace_absent": not (root / "Cargo.toml").exists(),
        "legacy_typescript_package_absent": not (root / "packages" / "rid-ts").exists(),
        "legacy_multilang_workflow_absent": not (root / ".github" / "workflows" / "multilang-core.yml").exists(),
        "legacy_multilang_benchmarks_absent": not (root / "benchmarks" / "multilang").exists(),
        "legacy_root_tests_absent": not any(
            path.name != "__init__.py" and not path.name.startswith("test_rid_v3_")
            for path in (root / "tests").glob("test_*.py")
        ),
        "exact_python_module_inventory": False,
        "package_release_documents_present": all((package / name).is_file() for name in ("README.md", "LICENSE", "pyproject.toml")),
        "stable_api_signature_tests_present": (package / "tests" / "test_stable_api_contract.py").is_file(),
        "stable_release_contract_present": (root / "docs" / "rid-v3" / "STABLE_3_0_0_RELEASE_QUALIFICATION.md").is_file(),
        "semantic_versioning_policy_present": (root / "docs" / "rid-v3" / "VERSIONING.md").is_file(),
        "v3_release_checklist_present": (root / "RELEASE_CHECKLIST.md").is_file(),
        "immutable_tag_protection_script_current": (
            'index("refs/tags/v*")' in (root / ".github" / "scripts" / "verify_release_protection.sh").read_text(encoding="utf-8")
        ),
        "v3_branch_protection_script_current": (
            all(
                context in (root / ".github" / "scripts" / "verify_release_protection.sh").read_text(encoding="utf-8")
                for context in (
                    "Package qualification (Python 3.10)",
                    "Package qualification (Python 3.11)",
                    "Package qualification (Python 3.12)",
                    "Package qualification (Python 3.13)",
                    "Package qualification (Python 3.14)",
                    "Standard-library storage comparison",
                    "Analyze Python with CodeQL",
                )
            )
            and "Core tests (Python 3.10)" not in (root / ".github" / "scripts" / "verify_release_protection.sh").read_text(encoding="utf-8")
            and ".parameters.require_extra_approval_for_unattributed_changes == false" in (root / ".github" / "scripts" / "verify_release_protection.sh").read_text(encoding="utf-8")
        ),
    }

    source_root = package / "src"
    expected_rid = {
        name.split("/", 1)[1]
        for name in PACKAGE_FILES
        if name != "rid_v3/__init__.py"  # public rid is an intentional namespace package
    }
    actual_rid = {
        path.relative_to(source_root / "rid").as_posix()
        for path in (source_root / "rid").rglob("*.py")
    }
    public_rid = {name.split("/", 1)[1] for name in PUBLIC_RID_FILES}
    missing = sorted(expected_rid - actual_rid)
    unexpected = sorted(actual_rid - expected_rid)
    checks["exact_python_module_inventory"] = (
        not missing and not unexpected and actual_rid == public_rid
    )

    codeql_path = root / ".github" / "workflows" / "rid-v3-codeql.yml"
    codeql_text = codeql_path.read_text(encoding="utf-8") if codeql_path.is_file() else ""
    checks["codeql_python_analysis_configured"] = (
        "pull_request:" in codeql_text
        and "languages: python" in codeql_text
        and "security-events: write" in codeql_text
        and len(re.findall(r"github/codeql-action/(?:init|analyze)@[0-9a-f]{40}", codeql_text)) == 2
    )
    dependabot_path = root / ".github" / "dependabot.yml"
    dependabot_text = dependabot_path.read_text(encoding="utf-8") if dependabot_path.is_file() else ""
    checks["v3_build_tool_dependabot_target"] = (
        "package-ecosystem: pip" in dependabot_text
        and "directory: /packages/rid-v3-core/tools" in dependabot_text
    )

    workflow_path = root / ".github" / "workflows" / "rid-v3-storage.yml"
    workflow = workflow_path.read_text(encoding="utf-8") if workflow_path.is_file() else ""
    for phase in range(33, 39):
        checks[f"phase_{phase}_qualification_registered"] = f"Run Phase {phase}" in workflow
    checks["phase_33_process_workers_qualified"] = "Run Phase 33 process execution tests" in workflow
    checks["phase_33_remote_transport_qualified"] = "Run Phase 33 remote worker transport tests" in workflow
    checks["phase_34_streaming_data_qualified"] = "Run Phase 34 streaming data pipeline tests" in workflow

    failures = tuple(name for name, passed in checks.items() if not passed)
    return {
        "status": "ready_for_release_candidate_review" if not failures else "blocked",
        "checks": checks,
        "failures": failures,
        "missing_modules": tuple(missing),
        "unexpected_modules": tuple(unexpected),
        "scope": "RIDPy 3.1.0 release candidate; no publication performed",
    }


def main() -> None:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    try:
        report = audit_release_tree(root)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"release-readiness audit failed: {exc}") from exc
    print(json.dumps(report, sort_keys=True, indent=2))
    if report["status"] != "ready_for_release_candidate_review":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
