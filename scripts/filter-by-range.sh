#!/usr/bin/env bash
# filter-by-range.sh — emit relative paths of notes whose frontmatter `date`
# falls within [start, end] AND whose frontmatter `author` matches.
#
# Usage:
#   scripts/filter-by-range.sh --start <YYYY-MM-DD> --end <YYYY-MM-DD> --author <id> [--notes-dir notes]
#
# Output: one relative path per line on stdout. Errors on stderr, non-zero exit.
# No shared state with other helpers. Stdlib + pyyaml only.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

START=""
END=""
AUTHOR=""
NOTES_DIR="$REPO_ROOT/notes"

usage() {
    cat >&2 <<EOF
Usage: $0 --start <YYYY-MM-DD> --end <YYYY-MM-DD> --author <manager-id> [--notes-dir <path>]

Emits relative paths (one per line) of notes whose frontmatter date is in [start, end]
AND whose frontmatter author matches.
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --start) START="$2"; shift 2 ;;
        --end) END="$2"; shift 2 ;;
        --author) AUTHOR="$2"; shift 2 ;;
        --notes-dir) NOTES_DIR="$2"; shift 2 ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Error: unknown argument: $1" >&2; usage; exit 2 ;;
    esac
done

if [[ -z "$START" || -z "$END" || -z "$AUTHOR" ]]; then
    echo "Error: --start, --end, and --author are required" >&2
    usage
    exit 2
fi

if [[ ! -d "$NOTES_DIR" ]]; then
    echo "Error: notes directory not found: $NOTES_DIR" >&2
    exit 2
fi

if command -v uv >/dev/null 2>&1 && [[ -f "$REPO_ROOT/pyproject.toml" ]]; then
    PYTHON_CMD=(uv run --quiet python3)
else
    PYTHON_CMD=(python3)
fi

HELPER="$SCRIPT_DIR/_filter_by_range.py"
if [[ ! -f "$HELPER" ]]; then
    echo "Error: helper not found: $HELPER" >&2
    exit 2
fi

"${PYTHON_CMD[@]}" "$HELPER" "$START" "$END" "$AUTHOR" "$NOTES_DIR" "$REPO_ROOT"
