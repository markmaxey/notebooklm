#!/usr/bin/env bash
set -euo pipefail

echo "=== 1. Checking Dependencies & Lockfile ==="
uv sync --all-groups

echo "=== 2. Running Ruff Linter ==="
uv run ruff check .

echo "=== 3. Checking Ruff Formatting ==="
uv run ruff format --check .

echo "=== 4. Running Type Checker (ty) ==="
uv run ty check

echo "=== 5. Running Full Pytest Test Suite ==="
uv run pytest

echo "=== 6. Evaluating CI Security Vulnerability Gate ==="
uv run python -c "from notebookbridge.services.ci_security_gate import CISecurityGate; gate = CISecurityGate(); report = gate.evaluate_vulnerabilities(); exit(report.exit_code)"

echo "=== 7. Validating Mermaid Diagrams in Documentation ==="
validate-mermaid docs/architecture/*.md

echo "=== 8. Verifying Release Assets Probe (Mock Mode) ==="
uv run python scripts/verify_published_packages.py --mock

echo "=== ✅ All Local Validation Gates Passed Successfully ==="
