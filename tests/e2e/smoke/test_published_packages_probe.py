"""Opt-in E2E smoke test probing published GitHub release assets and container images."""

import os

import pytest
from scripts.verify_published_packages import verify_published_assets


@pytest.mark.smoke
def test_published_packages_probe_mock_mode():
    """Verify published packages verification probe works in mock mode."""
    res = verify_published_assets(repo="markmaxey/notebookbridge", tag="v3.0.0", mock_mode=True)
    assert res["status"] == "ok"
    assert len(res["assets"]) >= 4
    for asset in res["assets"]:
        assert asset["available"] is True


@pytest.mark.live_smoke
def test_published_packages_probe_live():
    """Opt-in live probe verifying v3.0.0 published assets on GitHub Releases."""
    if not os.getenv("NOTEBOOKLM_CHECK_PUBLISHED") and not os.getenv("NOTEBOOKLM_LIVE_SMOKE"):
        pytest.skip(
            "Opt-in live published package probe skipped. Set NOTEBOOKLM_CHECK_PUBLISHED=true."
        )

    res = verify_published_assets(repo="markmaxey/notebookbridge", tag="v3.0.0", mock_mode=False)
    assert res["status"] == "ok", f"Release metadata query failed: {res.get('error')}"
    assert len(res["assets"]) > 0, "No assets found in release v3.0.0"
