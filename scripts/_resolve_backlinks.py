"""Helper for scripts/resolve-backlinks.sh.

Reads note text from stdin. Writes resolved people/<slug>.md paths to stdout
(deduped, sorted) and '? <slug>' for unresolved backlinks to stderr.
"""

import os
import re
import sys

BACKLINK_RE = re.compile(r"\[\[([^\[\]\|]+?)(?:\|[^\[\]]*)?\]\]")


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("Usage: _resolve_backlinks.py <people-dir> <repo-root>", file=sys.stderr)
        return 2
    people_dir, repo_root = argv[1], argv[2]
    text = sys.stdin.read()

    slugs: list[str] = []
    seen: set[str] = set()
    for m in BACKLINK_RE.finditer(text):
        raw = m.group(1).strip()
        if "/" in raw:
            continue
        if raw in seen:
            continue
        seen.add(raw)
        slugs.append(raw)

    resolved: list[str] = []
    unresolved: list[str] = []
    for slug in slugs:
        candidate = os.path.join(people_dir, f"{slug}.md")
        if os.path.isfile(candidate):
            resolved.append(os.path.relpath(candidate, repo_root))
        else:
            unresolved.append(slug)

    for r in sorted(resolved):
        print(r)
    for u in unresolved:
        print(f"? {u}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
