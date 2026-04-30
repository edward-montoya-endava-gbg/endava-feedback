#!/usr/bin/env python3
"""Assert that a note's frontmatter `author` matches the current git user's manager-id.

Implements the runtime path guard from CLAUDE.md and FR12 / NFR-S2. Used by /polish
before any in-place rewrite or commit. Same logic is re-used by /check-notes (read
filter) and /feedback (read filter + write target).

Exits 0 if the assertion holds, 1 with a human-readable error if it does not. The
error message is exactly the form prescribed in epics.md Story 2.7:

    Refusing to polish: note author '<other-id>' does not match current user '<my-id>'.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# Local import — keep co-located with the polish skill scripts.
sys.path.insert(0, str(Path(__file__).parent))
from manager_id import resolve_manager_id  # type: ignore[import-not-found]

try:
    import yaml
except ImportError:
    print("author_guard: pyyaml is required. Run `uv sync` first.", file=sys.stderr)
    sys.exit(2)


FRONTMATTER_RE = re.compile(r"\A---\n(?P<fm>.*?)\n---\n", re.DOTALL)


def read_frontmatter_author(note_path: Path) -> str | None:
    text = note_path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    if not match:
        return None
    try:
        fm = yaml.safe_load(match.group("fm")) or {}
    except yaml.YAMLError:
        return None
    return fm.get("author") if isinstance(fm, dict) else None


def main() -> int:
    parser = argparse.ArgumentParser(description="Assert frontmatter author matches current user.")
    parser.add_argument("note_path", type=Path)
    parser.add_argument(
        "--action",
        default="polish",
        help="Verb used in the error message (e.g., polish, check-notes, feedback).",
    )
    args = parser.parse_args()

    if not args.note_path.is_file():
        print(f"author_guard: file not found: {args.note_path}", file=sys.stderr)
        return 1

    try:
        current = resolve_manager_id()
    except (RuntimeError, ValueError) as exc:
        print(f"author_guard: {exc}", file=sys.stderr)
        return 1

    note_author = read_frontmatter_author(args.note_path)
    if note_author is None:
        print(
            f"author_guard: could not read frontmatter `author` from {args.note_path}",
            file=sys.stderr,
        )
        return 1

    if note_author != current:
        print(
            f"Refusing to {args.action}: note author '{note_author}' does not match current user '{current}'.",
            file=sys.stderr,
        )
        return 1

    print(current)
    return 0


if __name__ == "__main__":
    sys.exit(main())
