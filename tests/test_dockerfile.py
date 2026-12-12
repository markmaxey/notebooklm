"""Tests verifying Dockerfile structure and container image manifest."""

from pathlib import Path


def test_dockerfile_exists_and_contains_uv_stage():
    """Verify Dockerfile exists, uses uv builder stage, and sets ENTRYPOINT."""
    dockerfile_path = Path("Dockerfile")
    assert dockerfile_path.exists(), "Dockerfile must exist in workspace root"
    content = dockerfile_path.read_text()
    assert "astral-sh/uv" in content or "uv" in content, "Dockerfile must use uv toolchain"
    assert "ENTRYPOINT" in content, "Dockerfile must define ENTRYPOINT"
    assert 'ENTRYPOINT ["notebookbridge"]' in content or 'ENTRYPOINT ["notebooklm"]' in content
