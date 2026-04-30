#!/usr/bin/env bash
# resolve-backlinks.sh — resolve [[person-name]] backlinks in note text to canonical
# people/<person>.md paths.
#
# Usage:
#   scripts/resolve-backlinks.sh --file path/to/note.md [--people-dir people]
#   cat note.md | scripts/resolve-backlinks.sh [--people-dir people]
#
# Output:
#   stdout: one canonical people/<slug>.md path per resolved backlink (deduped, sorted)
#   stderr: '? <slug>' for every backlink that could not be resolved (NFR-R5)
#
# Exit:
#   0 — completed (with or without unresolved backlinks; unresolved are warnings, not errors)
#   2 — invalid arguments
#
# No shared state with other helpers. Stdlib only.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

FILE=""
PEOPLE_DIR="$REPO_ROOT/people"

usage() {
    cat >&2 <<EOF
Usage: $0 [--file <note-path>] [--people-dir <path>]

Resolves [[person-name]] backlinks to canonical people/<slug>.md paths.
If --file is omitted, reads note text from stdin.
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --file) FILE="$2"; shift 2 ;;
        --people-dir) PEOPLE_DIR="$2"; shift 2 ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Error: unknown argument: $1" >&2; usage; exit 2 ;;
    esac
done

if [[ -n "$FILE" && ! -f "$FILE" ]]; then
    echo "Error: --file not found: $FILE" >&2
    exit 2
fi

if [[ ! -d "$PEOPLE_DIR" ]]; then
    echo "Error: people directory not found: $PEOPLE_DIR" >&2
    exit 2
fi

if command -v uv >/dev/null 2>&1 && [[ -f "$REPO_ROOT/pyproject.toml" ]]; then
    PYTHON_CMD=(uv run --quiet python3)
else
    PYTHON_CMD=(python3)
fi

HELPER="$SCRIPT_DIR/_resolve_backlinks.py"
if [[ ! -f "$HELPER" ]]; then
    echo "Error: helper not found: $HELPER" >&2
    exit 2
fi

if [[ -n "$FILE" ]]; then
    "${PYTHON_CMD[@]}" "$HELPER" "$PEOPLE_DIR" "$REPO_ROOT" < "$FILE"
else
    "${PYTHON_CMD[@]}" "$HELPER" "$PEOPLE_DIR" "$REPO_ROOT"
fi
