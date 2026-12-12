"""Tests verifying Quick Start installation instructions in README.md and ACCEPTANCE_TESTING.md."""

from pathlib import Path


def test_readme_contains_quickstart_package_matrix():
    """Verify README.md contains quick start sections for apt, yum/dnf, pip wheel, and docker/podman."""
    readme = Path("README.md").read_text()

    assert "apt" in readme.lower(), "README.md must describe APT installation"
    assert "yum" in readme.lower() or "dnf" in readme.lower(), "README.md must describe YUM/DNF installation"
    assert "pip install" in readme.lower(), "README.md must describe pip wheel installation"
    assert "docker" in readme.lower() or "podman" in readme.lower(), "README.md must describe Docker/Podman usage"


def test_acceptance_testing_contains_quickstart_matrix():
    """Verify docs/ACCEPTANCE_TESTING.md contains quick start matrix."""
    testing_doc = Path("docs/ACCEPTANCE_TESTING.md").read_text()

    assert "apt" in testing_doc.lower()
    assert "yum" in testing_doc.lower() or "dnf" in testing_doc.lower()
    assert "pip" in testing_doc.lower()
    assert "docker" in testing_doc.lower() or "podman" in testing_doc.lower()
