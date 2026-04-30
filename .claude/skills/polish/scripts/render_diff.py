#!/usr/bin/env python3
"""Render a word-level diff between an original note and a polished version.

Output format (stdout, fenced markdown ready to display in Claude Code chat):

```diff
… file diff with unchanged context collapsed by default and changed sections expanded …
```

Strategy:
- Use stdlib difflib.SequenceMatcher at the word boundary to compute opcodes.
- Group opcodes into "hunks" of changed regions plus N tokens of context on each side.
- Emit each hunk with `+`/`-` prefixes for added/removed runs, blank lines between hunks.
- If no diff, emit the literal string "(no change)" so the caller knows the polish was a no-op.

This is presentation-only logic — it does not parse note structure (per Story 2.4).

Usage:
    render_diff.py --original <path> --polished <path>
    render_diff.py --original <path> --polished -        # polished from stdin
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

WORD_RE = re.compile(r"\S+|\s+")
CONTEXT_TOKENS = 8  # tokens of unchanged context shown around each changed region


def tokenize(text: str) -> list[str]:
    return WORD_RE.findall(text)


def render(original: str, polished: str) -> str:
    if original == polished:
        return "(no change)"

    a = tokenize(original)
    b = tokenize(polished)

    matcher = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    opcodes = matcher.get_opcodes()

    out_lines: list[str] = ["```diff"]
    in_change_block = False
    pending_context_after: list[str] = []

    def emit_context(tokens: list[str]) -> None:
        if not tokens:
            return
        text = "".join(tokens)
        # split on newlines to keep prefixes per-line
        for line in text.splitlines(keepends=False):
            out_lines.append(f"  {line}")

    def emit_remove(tokens: list[str]) -> None:
        text = "".join(tokens)
        for line in text.splitlines(keepends=False) or [""]:
            out_lines.append(f"- {line}")

    def emit_add(tokens: list[str]) -> None:
        text = "".join(tokens)
        for line in text.splitlines(keepends=False) or [""]:
            out_lines.append(f"+ {line}")

    for i, (op, i1, i2, j1, j2) in enumerate(opcodes):
        if op == "equal":
            tokens = a[i1:i2]
            if not in_change_block:
                # Pre-context: emit only the tail (CONTEXT_TOKENS) before next change.
                if i + 1 < len(opcodes):
                    emit_context(tokens[-CONTEXT_TOKENS:])
                # else: trailing equal at end-of-file; collapse entirely.
            else:
                if len(tokens) <= CONTEXT_TOKENS * 2:
                    # Bridge two change blocks — show all.
                    emit_context(tokens)
                else:
                    # Post-context for previous change.
                    emit_context(tokens[:CONTEXT_TOKENS])
                    out_lines.append("")
                    out_lines.append("@@ … unchanged region collapsed … @@")
                    out_lines.append("")
                    # Pre-context for next change.
                    emit_context(tokens[-CONTEXT_TOKENS:])
                    in_change_block = False
        elif op == "replace":
            emit_remove(a[i1:i2])
            emit_add(b[j1:j2])
            in_change_block = True
        elif op == "delete":
            emit_remove(a[i1:i2])
            in_change_block = True
        elif op == "insert":
            emit_add(b[j1:j2])
            in_change_block = True

    out_lines.append("```")
    return "\n".join(out_lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a word-level diff for /polish.")
    parser.add_argument("--original", type=Path, required=True)
    parser.add_argument(
        "--polished",
        type=str,
        required=True,
        help="Path to polished file, or `-` to read polished body from stdin.",
    )
    args = parser.parse_args()

    if not args.original.is_file():
        print(f"render_diff: original not found: {args.original}", file=sys.stderr)
        return 1
    original_text = args.original.read_text(encoding="utf-8")

    if args.polished == "-":
        polished_text = sys.stdin.read()
    else:
        polished_path = Path(args.polished)
        if not polished_path.is_file():
            print(f"render_diff: polished not found: {polished_path}", file=sys.stderr)
            return 1
        polished_text = polished_path.read_text(encoding="utf-8")

    sys.stdout.write(render(original_text, polished_text))
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
