#!/usr/bin/env bash
# lookup-references.sh — emit consolidated references-library content keyed by
# (grade, discipline). Used by /feedback to ground synthesis.
#
# Usage:
#   scripts/lookup-references.sh --grade SE --discipline development [--skills-root .claude/skills]
#
# Output:
#   stdout: a markdown-style bundle of always-include references plus the
#           discipline/grade-specific job descriptions, each section bracketed
#           by `<!-- BEGIN <path> -->` / `<!-- END <path> -->` markers.
#   stderr: human-readable error messages.
#
# Exit:
#   0 — success
#   2 — invalid arguments / unsupported discipline / missing references
#
# v1 supports --discipline development only. Stdlib only.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

GRADE=""
DISCIPLINE=""
SKILLS_ROOT="$REPO_ROOT/.claude/skills"

usage() {
    cat >&2 <<EOF
Usage: $0 --grade <JT|TL|ST|EN|SE|CL|SC> --discipline <development> [--skills-root <path>]

Emits the consolidated references bundle for the given grade and discipline.
v1 supports --discipline development only.
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --grade) GRADE="$2"; shift 2 ;;
        --discipline) DISCIPLINE="$2"; shift 2 ;;
        --skills-root) SKILLS_ROOT="$2"; shift 2 ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Error: unknown argument: $1" >&2; usage; exit 2 ;;
    esac
done

if [[ -z "$GRADE" || -z "$DISCIPLINE" ]]; then
    echo "Error: --grade and --discipline are required" >&2
    usage
    exit 2
fi

if [[ ! -d "$SKILLS_ROOT" ]]; then
    echo "Error: skills root not found: $SKILLS_ROOT" >&2
    exit 2
fi

if command -v uv >/dev/null 2>&1 && [[ -f "$REPO_ROOT/pyproject.toml" ]]; then
    PYTHON_CMD=(uv run --quiet python3)
else
    PYTHON_CMD=(python3)
fi

HELPER="$SCRIPT_DIR/_lookup_references.py"
if [[ ! -f "$HELPER" ]]; then
    echo "Error: helper not found: $HELPER" >&2
    exit 2
fi

"${PYTHON_CMD[@]}" "$HELPER" "$GRADE" "$DISCIPLINE" "$SKILLS_ROOT"
