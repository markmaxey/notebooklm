"""CI vulnerability gate and automated security remediation workflow service."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SEVERITY_LEVELS: dict[str, int] = {
    "LOW": 1,
    "MEDIUM": 2,
    "HIGH": 3,
    "CRITICAL": 4,
}


@dataclass(frozen=True)
class CISecurityReport:
    """Immutable report resulting from CI vulnerability evaluation."""

    passed: bool
    exit_code: int
    vulnerabilities: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    remediation_log: str = ""
    metrics: dict[str, Any] = field(default_factory=dict)


class CISecurityGate:
    """Evaluates security findings and enforces build gate thresholds."""

    def __init__(
        self,
        max_allowed_severity: str = "MEDIUM",
        *,
        fail_on_high_cve: bool = True,
        pii_scrub_enabled: bool = True,
    ) -> None:
        self.max_allowed_severity = max_allowed_severity.upper()
        self.fail_on_high_cve = fail_on_high_cve
        self.pii_scrub_enabled = pii_scrub_enabled
        self._max_level = SEVERITY_LEVELS.get(self.max_allowed_severity, 2)

    def sanitize_log(self, text: str) -> str:
        """Sanitize raw log output by scrubbing PII.

        Scrubs PII such as emails, tokens, user home paths, and IP addresses.

        Args:
            text: Raw diagnostic or log text.

        Returns:
            PII-scrubbed log text.
        """
        if not text:
            return ""

        sanitized = text

        # Redact email addresses
        sanitized = re.sub(
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
            "[REDACTED_EMAIL]",
            sanitized,
        )

        # Redact tokens, passwords, secrets, api keys
        sanitized = re.sub(
            r"(?i)\b(api[_-]?key|token|secret|password|auth|bearer)\b"
            r"(\s*[:=]\s*)(['\"]?)[A-Za-z0-9_\-\.~+/=]{8,}\3",
            r"\1\2[REDACTED]",
            sanitized,
        )

        # Redact user home paths (/home/username or /Users/username)
        sanitized = re.sub(
            r"/(?:home|Users)/[A-Za-z0-9_-]+",
            r"/[REDACTED_USER]",
            sanitized,
        )

        # Redact IPv4 addresses
        return re.sub(
            r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
            "[REDACTED_IP]",
            sanitized,
        )

    def evaluate_vulnerabilities(
        self,
        vulnerabilities: list[dict[str, Any]] | None = None,
        raw_log: str | None = None,
    ) -> CISecurityReport:
        """Evaluate vulnerability list against severity thresholds and build gate policies.

        Args:
            vulnerabilities: List of vulnerability dicts with cve_id, severity, remediated, package.
            raw_log: Optional raw log output to include and sanitize.

        Returns:
            CISecurityReport containing gate evaluation results and sanitized log.
        """
        vulns = vulnerabilities or []
        unremediated_high_cve_count = 0
        total_unremediated = 0

        log_lines: list[str] = ["=== CI Security Vulnerability Audit Log ==="]

        for vuln in vulns:
            cve_id = vuln.get("cve_id", "CVE-UNKNOWN")
            severity = str(vuln.get("severity", "LOW")).upper()
            remediated = bool(vuln.get("remediated", False))
            package = vuln.get("package", "unknown-package")
            details = vuln.get("details", "")

            sev_level = SEVERITY_LEVELS.get(severity, 1)

            if not remediated:
                total_unremediated += 1
                if sev_level >= SEVERITY_LEVELS["HIGH"]:
                    unremediated_high_cve_count += 1
                log_lines.append(
                    f"[VULNERABILITY] {cve_id} ({severity}) in {package}: "
                    f"{details} (Remediated: False)"
                )
            else:
                log_lines.append(
                    f"[RESOLVED] {cve_id} ({severity}) in {package} (Remediated: True)"
                )

        if raw_log:
            log_lines.append("--- Diagnostic Output ---")
            log_lines.append(raw_log)

        raw_remediation_log = "\n".join(log_lines)
        if self.pii_scrub_enabled:
            remediation_log = self.sanitize_log(raw_remediation_log)
        else:
            remediation_log = raw_remediation_log

        exceeds_threshold = total_unremediated > 0 and any(
            SEVERITY_LEVELS.get(str(v.get("severity", "LOW")).upper(), 1) > self._max_level
            for v in vulns
            if not v.get("remediated", False)
        )

        failed = bool(
            (self.fail_on_high_cve and unremediated_high_cve_count > 0) or exceeds_threshold
        )

        passed = not failed
        exit_code = 1 if failed else 0

        metrics = {
            "total_vulnerabilities": len(vulns),
            "total_unremediated": total_unremediated,
            "unremediated_high_cve_count": unremediated_high_cve_count,
            "gate_passed": passed,
        }

        return CISecurityReport(
            passed=passed,
            exit_code=exit_code,
            vulnerabilities=tuple(vulns),
            remediation_log=remediation_log,
            metrics=metrics,
        )

    def export_remediation_log(
        self,
        report: CISecurityReport,
        target_path: str | Path,
    ) -> Path:
        """Export sanitized security remediation log to a file on disk.

        Args:
            report: CISecurityReport containing the remediation log.
            target_path: File path where the log should be saved.

        Returns:
            Path object pointing to the written log file.
        """
        dest = Path(target_path).resolve()
        dest.parent.mkdir(parents=True, exist_ok=True)
        sanitized_content = (
            self.sanitize_log(report.remediation_log)
            if self.pii_scrub_enabled
            else report.remediation_log
        )
        dest.write_text(sanitized_content, encoding="utf-8")
        return dest
