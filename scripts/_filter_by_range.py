"""Helper for scripts/filter-by-range.sh.

Emits relative paths (one per line, sorted by date) of notes whose frontmatter
`date` is in [start, end] AND `author` matches.
"""

import os
import re
import sys
from datetime import date

try:
    import yaml
except ImportError:
    print("Error: pyyaml not installed (run `uv sync`)", file=sys.stderr)
    sys.exit(2)

ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def parse_frontmatter(path: str) -> dict | None:
    try:
        with open(path, "r", encoding="utf-8") as f:
            head = f.read(8192)
    except OSError:
        return None
    m = FM_RE.match(head)
    if not m:
        return None
    try:
        data = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return None
    return data if isinstance(data, dict) else None


def main(argv: list[str]) -> int:
    if len(argv) != 6:
        print(
            "Usage: _filter_by_range.py <start> <end> <author> <notes-dir> <repo-root>",
            file=sys.stderr,
        )
        return 2

    start_s, end_s, author, notes_dir, repo_root = argv[1:6]

    if not ISO_RE.match(start_s) or not ISO_RE.match(end_s):
        print("Error: --start and --end must be ISO dates (YYYY-MM-DD)", file=sys.stderr)
        return 2
    try:
        start = date.fromisoformat(start_s)
        end = date.fromisoformat(end_s)
    except ValueError as e:
        print(f"Error: invalid date: {e}", file=sys.stderr)
        return 2
    if start > end:
        print(f"Error: start ({start_s}) must be <= end ({end_s})", file=sys.stderr)
        return 2

    matches: list[tuple[date, str]] = []
    for root, dirs, files in os.walk(notes_dir):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for fname in files:
            if not fname.endswith(".md"):
                continue
            if fname.startswith("_"):
                continue
            full = os.path.join(root, fname)
            fm = parse_frontmatter(full)
            if not fm:
                continue
            if fm.get("author") != author:
                continue
            d = fm.get("date")
            if isinstance(d, str):
                try:
                    d = date.fromisoformat(d)
                except ValueError:
                    continue
            if not isinstance(d, date):
                continue
            if start <= d <= end:
                matches.append((d, os.path.relpath(full, repo_root)))

    matches.sort()
    for _, rel in matches:
        print(rel)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
