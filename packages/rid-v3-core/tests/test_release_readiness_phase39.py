"""Phase 39 release governance contract tests."""
from pathlib import Path
import runpy


def test_release_readiness_contract_requires_v3_only_repository():
    root = Path(__file__).resolve().parents[3]
    script = root / "packages/rid-v3-core/tools/release_readiness.py"
    report = runpy.run_path(str(script))["audit_release_tree"](root)
    assert report["status"] == "ready_for_release_candidate_review", report
    assert all(report["checks"].values())
    assert report["scope"].startswith("RID V3-only 3.0.0 release candidate")


def test_release_readiness_is_not_a_publication_claim():
    root = Path(__file__).resolve().parents[3]
    script = root / "packages/rid-v3-core/tools/release_readiness.py"
    report = runpy.run_path(str(script))["audit_release_tree"](root)
    assert "no publication performed" in report["scope"]
