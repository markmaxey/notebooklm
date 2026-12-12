"""Tests verifying documentation instructions for published package probe execution."""

from pathlib import Path


def test_acceptance_testing_contains_published_probe_instructions():
    """Verify ACCEPTANCE_TESTING.md describes published package verification probe."""
    doc = Path("docs/ACCEPTANCE_TESTING.md").read_text()
    assert "test_published_packages_probe.py" in doc
    assert "verify_published_packages.py" in doc
    assert "NOTEBOOKLM_CHECK_PUBLISHED=true" in doc


def test_readme_contains_published_probe_reference():
    """Verify README.md references published package verification probe."""
    readme = Path("README.md").read_text()
    assert "verify_published_packages.py" in readme or "test_published_packages_probe.py" in readme
