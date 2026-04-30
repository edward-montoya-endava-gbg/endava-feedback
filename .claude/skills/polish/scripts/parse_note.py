#!/usr/bin/env python3
"""Parse a daily note into (frontmatter dict, sections dict, raw_body str).

Used by the /polish skill to produce a structured representation of a note before
the LLM restructures it. Returns JSON on stdout for easy consumption from the
SKILL.md workflow:

    {
      "path": "notes/2026-04-30-daily.md",
      "frontmatter": {"date": "2026-04-30", "author": "sofia-gomez"},
      "sections": {
        "Description": "...",
        "Feedback": "..."
      },
      "raw_body": "<everything after closing frontmatter ---, verbatim>",
      "issues": []
    }

Exits non-zero on any parse error with a human-readable stderr message
(NFR-R5 — no silent failures).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("parse_note: pyyaml is required. Run `uv sync` first.", file=sys.stderr)
    sys.exit(2)


FRONTMATTER_RE = re.compile(r"\A---\n(?P<fm>.*?)\n---\n(?P<body>.*)\Z", re.DOTALL)
SECTION_RE = re.compile(r"^## +(?P<title>.+?)\s*$", re.MULTILINE)


def parse_frontmatter(text: str) -> tuple[dict, str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        raise ValueError(
            "Note is missing YAML frontmatter delimited by `---` lines at the top of the file."
        )
    try:
        fm = yaml.safe_load(match.group("fm")) or {}
    except yaml.YAMLError as exc:
        raise ValueError(f"YAML frontmatter is malformed: {exc}") from exc
    if not isinstance(fm, dict):
        raise ValueError("YAML frontmatter must be a mapping.")
    return fm, match.group("body")


def split_sections(body: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    matches = list(SECTION_RE.finditer(body))
    if not matches:
        return sections
    for i, m in enumerate(matches):
        title = m.group("title").strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        sections[title] = body[start:end].strip()
    return sections


def detect_issues(fm: dict, sections: dict[str, str]) -> list[str]:
    issues: list[str] = []
    for required in ("date", "author"):
        if required not in fm:
            issues.append(f"frontmatter is missing required field `{required}` (SPEC-FRONTMATTER-01)")
    date_value = fm.get("date")
    if isinstance(date_value, str) and not re.match(r"^\d{4}-\d{2}-\d{2}$", date_value):
        issues.append(f"frontmatter `date` is not ISO 8601 (SPEC-FRONTMATTER-02): {date_value!r}")
    author_value = fm.get("author")
    if isinstance(author_value, str) and not re.match(r"^[a-z0-9][a-z0-9-]*$", author_value):
        issues.append(f"frontmatter `author` is not a slug (SPEC-FRONTMATTER-03): {author_value!r}")
    expected_section = "Feedback"
    if expected_section not in sections:
        issues.append(
            f"missing `## {expected_section}` section — daily notes must contain a Feedback section."
        )
    return issues


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: parse_note.py <path/to/note.md>", file=sys.stderr)
        return 2
    note_path = Path(argv[1])
    if not note_path.is_file():
        print(f"parse_note: file not found: {note_path}", file=sys.stderr)
        return 2

    text = note_path.read_text(encoding="utf-8")
    try:
        fm, body = parse_frontmatter(text)
    except ValueError as exc:
        print(f"parse_note: {exc}", file=sys.stderr)
        return 1

    sections = split_sections(body)
    issues = detect_issues(fm, sections)

    output = {
        "path": str(note_path),
        "frontmatter": fm,
        "sections": sections,
        "raw_body": body,
        "issues": issues,
    }
    json.dump(output, sys.stdout, indent=2, ensure_ascii=False, default=str)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
