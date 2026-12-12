"""Tests verifying RPM specfile structure and package build script existence."""

from pathlib import Path


def test_rpm_specfile_and_build_script_exist():
    """Verify notebookbridge RPM specfile and build_packages.sh script exist."""
    spec_path = Path("packaging/notebookbridge-rpm.spec")
    script_path = Path("scripts/build_packages.sh")

    assert spec_path.exists(), "RPM Specfile must exist under packaging/"
    assert script_path.exists(), "build_packages.sh must exist under scripts/"

    spec_content = spec_path.read_text()
    assert "notebookbridge" in spec_content
    assert "Version:" in spec_content
    assert "License:" in spec_content

    script_content = script_path.read_text()
    assert "build" in script_content or "rpmbuild" in script_content
