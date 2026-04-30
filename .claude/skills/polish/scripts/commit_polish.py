#!/usr/bin/env python3
"""Auto-commit a polished note with `polish:` prefix scoped to a single file path.

Implements FR9, SPEC-COMMIT-01. NEVER uses `git add .` or `git add -A`. The exact
commit message format is `polish: <basename>`. If git is unconfigured, the index is
dirty in a way that would force a non-scoped commit, or the commit fails for any
reason, this script exits non-zero with a human-readable error and does NOT modify
the working tree (Story 2.6 acceptance criterion).
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def run(args: list[str], cwd: Path | None = None) -> tuple[int, str, str]:
    proc = subprocess.run(args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Auto-commit a polished note.")
    parser.add_argument("note_path", type=Path)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the commands that would run without executing the commit.",
    )
    args = parser.parse_args()

    note_path = args.note_path
    if not note_path.is_file():
        print(f"commit_polish: file not found: {note_path}", file=sys.stderr)
        return 1

    # Resolve repo root.
    rc, repo_root, err = run(["git", "rev-parse", "--show-toplevel"])
    if rc != 0:
        print(
            f"commit_polish: not inside a git repository ({err or 'git rev-parse failed'}).",
            file=sys.stderr,
        )
        return 1
    repo_path = Path(repo_root)

    # Path relative to repo root — git add accepts repo-relative paths.
    try:
        rel = note_path.resolve().relative_to(repo_path.resolve())
    except ValueError:
        print(
            f"commit_polish: {note_path} is not inside the repo at {repo_path}",
            file=sys.stderr,
        )
        return 1

    basename = note_path.name
    commit_message = f"polish: {basename}"

    add_cmd = ["git", "add", "--", str(rel)]
    commit_cmd = ["git", "commit", "-m", commit_message, "--", str(rel)]

    if args.dry_run:
        print(" ".join(add_cmd))
        print(" ".join(commit_cmd))
        return 0

    rc, _, err = run(add_cmd, cwd=repo_path)
    if rc != 0:
        print(f"commit_polish: git add failed: {err}", file=sys.stderr)
        return 1

    rc, out, err = run(commit_cmd, cwd=repo_path)
    if rc != 0:
        # Try to leave the index in the same state we found it: unstage what we just staged.
        run(["git", "reset", "HEAD", "--", str(rel)], cwd=repo_path)
        print(f"commit_polish: git commit failed: {err or out}", file=sys.stderr)
        return 1

    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
