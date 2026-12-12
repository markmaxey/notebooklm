"""Unit tests for published package verification script."""

from scripts.verify_published_packages import verify_published_assets


def test_verify_published_assets_mock_mode():
    """Verify verify_published_assets returns structured dictionary in mock mode."""
    result = verify_published_assets(repo="markmaxey/notebookbridge", tag="v3.0.0", mock_mode=True)

    assert isinstance(result, dict)
    assert result["tag"] == "v3.0.0"
    assert result["status"] == "ok"
    assert len(result["assets"]) > 0
    assert "ghcr_container" in result
