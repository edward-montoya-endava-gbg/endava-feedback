#!/usr/bin/env bash
# validate-spec.sh — extract every fenced YAML block in polished-note-spec.md and
# validate each against the rule schema. Thin bash wrapper around scripts/validate_spec.py.
#
# Exit codes:
#   0 — every YAML block is well-formed.
#   1 — malformed block(s); offending rule_id(s) printed on stderr.
#   2 — usage / IO error.
#
# See FR30, NFR-M3, NFR-M4. Designed to run as both a local pre-commit hook (optional)
# and a CI gate (mandatory).
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
spec_path="${1:-${repo_root}/polished-note-spec.md}"

cd "${repo_root}"

# Prefer `uv run` so the pyyaml dep is satisfied via the locked UV env.
# Fall back to plain python3 if UV is not installed (CI may use either).
if command -v uv >/dev/null 2>&1; then
  exec uv run python scripts/validate_spec.py "${spec_path}"
elif command -v python3 >/dev/null 2>&1; then
  exec python3 scripts/validate_spec.py "${spec_path}"
else
  echo "validate-spec: neither 'uv' nor 'python3' found on PATH." >&2
  exit 2
fi
