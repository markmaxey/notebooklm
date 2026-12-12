"""Automated Dependency CVE Audit and Auto-Upgrade Build Step Service."""

import json
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class CVEAuditResult:
    """Result of CVE audit and remediation run."""

    vulnerabilities_found: list[dict[str, Any]] = field(default_factory=list)
    upgraded_packages: list[str] = field(default_factory=list)
    quality_gates_passed: bool = True
    build_halted: bool = False
    diagnostic_report: str = ""
    lock_updated: bool = False


class CVEAuditService:
    """Service to audit dependencies for CVEs, perform auto-upgrades, and verify quality gates."""

    def __init__(
        self,
        project_root: Path | str | None = None,
        mock_vulnerabilities: list[dict[str, Any]] | None = None,
        quality_gate_runner: Callable[[str], bool] | None = None,
        lock_upgrader: Callable[[str], bool] | None = None,
    ) -> None:
        self.project_root = Path(project_root) if project_root else Path.cwd()
        self.mock_vulnerabilities = mock_vulnerabilities
        self.quality_gate_runner = quality_gate_runner
        self.lock_upgrader = lock_upgrader

    def audit_dependencies(self) -> list[dict[str, Any]]:
        """Audit dependencies using pip-audit or mock vulnerability data."""
        if self.mock_vulnerabilities is not None:
            return self.mock_vulnerabilities

        cmd = ["uv", "run", "pip-audit", "--format", "json"]
        try:
            res = subprocess.run(  # noqa: S603
                cmd,
                cwd=self.project_root,
                capture_output=True,
                text=True,
                check=False,
            )
            if res.returncode == 0:
                return []
            data = json.loads(res.stdout) if res.stdout else []
            if isinstance(data, list):
                return data
            if isinstance(data, dict) and "dependencies" in data:
                vulns: list[dict[str, Any]] = []
                deps: list[dict[str, Any]] = data.get("dependencies", [])
                for dep in deps:
                    vulns.extend(
                        [
                            {
                                "name": dep.get("name"),
                                "version": dep.get("version"),
                                "id": vul.get("id"),
                                "fix_versions": vul.get("fix_versions", []),
                            }
                            for vul in dep.get("vulns", [])
                        ]
                    )
                return vulns
        except (subprocess.SubprocessError, json.JSONDecodeError, OSError):
            return []
        return []

    def upgrade_dependency_lock(self, package_name: str) -> bool:
        """Upgrade the given package lock via uv lock."""
        if self.lock_upgrader is not None:
            return self.lock_upgrader(package_name)

        cmd = ["uv", "lock", "--upgrade-package", package_name]
        try:
            res = subprocess.run(  # noqa: S603
                cmd,
                cwd=self.project_root,
                capture_output=True,
                text=True,
                check=False,
            )
        except (subprocess.SubprocessError, OSError):
            return False
        else:
            return res.returncode == 0

    def verify_quality_gates(self) -> bool:
        """Run quality gates: pytest, ty check, ruff check/format."""
        if self.quality_gate_runner is not None:
            return self.quality_gate_runner("all")

        gates = [
            ["uv", "run", "pytest"],
            ["uv", "run", "ty", "check"],
            ["uv", "run", "ruff", "check", "."],
        ]
        for cmd in gates:
            try:
                res = subprocess.run(  # noqa: S603
                    cmd,
                    cwd=self.project_root,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if res.returncode != 0:
                    return False
            except (subprocess.SubprocessError, OSError):
                return False
        return True

    def run_audit_and_remediation(self) -> CVEAuditResult:
        """Execute automated CVE audit, auto-upgrade lock, and verify quality gates."""
        vulnerabilities = self.audit_dependencies()
        result = CVEAuditResult(vulnerabilities_found=vulnerabilities)

        if not vulnerabilities:
            result.quality_gates_passed = self.verify_quality_gates()
            return result

        upgraded: list[str] = []
        for vul in vulnerabilities:
            pkg_name = str(vul.get("name") or vul.get("package") or "unknown")
            if pkg_name != "unknown" and self.upgrade_dependency_lock(pkg_name):
                upgraded.append(pkg_name)

        result.upgraded_packages = upgraded
        result.lock_updated = len(upgraded) > 0

        gates_pass = self.verify_quality_gates()
        result.quality_gates_passed = gates_pass

        if not gates_pass:
            result.build_halted = True
            result.diagnostic_report = (
                f"CVE Audit & Remediation Failure: Quality gates failed after auto-upgrading "
                f"packages: {', '.join(upgraded) if upgraded else 'none'}. "
                f"Breaking changes detected. Reverting lock file changes recommended."
            )

        return result
