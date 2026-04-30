#!/usr/bin/env python3
"""Validate every fenced YAML block in polished-note-spec.md against the rule schema.

Called by scripts/validate-spec.sh — keeps the bash thin and the schema logic in Python
where pyyaml is already a v1-permitted dependency. See FR30, NFR-M3, NFR-M4.

Exit codes:
  0 — every YAML block is well-formed and matches the schema.
  1 — at least one block is malformed; first offending rule_id (or block index) is named on stderr.
  2 — usage / IO error.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print(
        "validate-spec: pyyaml is required. Run `uv sync` first.",
        file=sys.stderr,
    )
    sys.exit(2)


VALID_TYPES = {
    "structure",
    "phrasing",
    "backlink",
    "bilingual",
    "frontmatter",
    "git",
    "meta",
}
VALID_APPLIES_TO = {
    "daily-note",
    "people-note",
    "observation",
    "frontmatter",
    "body",
}
VALID_SEVERITIES = {"error", "warning"}
VALID_CHECK_KINDS = {
    "regex",
    "field_present",
    "field_pattern",
    "git",
    "wikilink",
    "composite",
}

REQUIRED_RULE_FIELDS = {
    "rule_id",
    "type",
    "applies_to",
    "severity",
    "summary",
    "check",
    "fix_hint",
}

RULE_ID_PATTERN = re.compile(r"^SPEC-[A-Z]+-\d{2}$")
YAML_BLOCK_PATTERN = re.compile(
    r"^```yaml\n(?P<body>.*?)\n```$",
    re.DOTALL | re.MULTILINE,
)


def extract_yaml_blocks(spec_path: Path) -> list[tuple[int, str]]:
    """Return list of (line_number, block_body) for every ```yaml block in the spec.

    Line number is 1-indexed and points at the opening fence, useful for error messages.
    """
    text = spec_path.read_text(encoding="utf-8")
    blocks: list[tuple[int, str]] = []
    for match in YAML_BLOCK_PATTERN.finditer(text):
        line_number = text[: match.start()].count("\n") + 1
        blocks.append((line_number, match.group("body")))
    return blocks


def validate_check(check: object, rule_id: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(check, dict):
        return [f"{rule_id}: `check` must be an object."]
    kind = check.get("kind")
    if kind not in VALID_CHECK_KINDS:
        errors.append(
            f"{rule_id}: check.kind must be one of {sorted(VALID_CHECK_KINDS)}, got {kind!r}."
        )
    if "target" not in check:
        errors.append(f"{rule_id}: check.target is required.")
    if kind in {"regex", "field_pattern"}:
        if "pattern" not in check:
            errors.append(f"{rule_id}: check.pattern is required when kind is {kind!r}.")
        else:
            try:
                re.compile(check["pattern"])
            except re.error as exc:
                errors.append(f"{rule_id}: check.pattern is not a valid regex: {exc}.")
        if kind == "regex" and "must_match" not in check:
            errors.append(f"{rule_id}: check.must_match is required when kind is 'regex'.")
    if kind in {"composite", "field_present"}:
        fields = check.get("fields")
        if not isinstance(fields, list) or not fields:
            errors.append(
                f"{rule_id}: check.fields must be a non-empty list when kind is {kind!r}."
            )
    return errors


def validate_rule(block_body: str, line_number: int) -> tuple[str | None, list[str]]:
    """Return (rule_id_or_None, errors). rule_id is None if the block was unparseable."""
    try:
        data = yaml.safe_load(block_body)
    except yaml.YAMLError as exc:
        return None, [f"line {line_number}: YAML parse error: {exc}"]
    if not isinstance(data, dict):
        return None, [f"line {line_number}: YAML block must be a mapping, got {type(data).__name__}."]
    rule_id = data.get("rule_id")
    if not isinstance(rule_id, str):
        return None, [f"line {line_number}: rule_id is missing or not a string."]
    errors: list[str] = []
    if not RULE_ID_PATTERN.match(rule_id):
        errors.append(
            f"{rule_id}: rule_id must match SPEC-<TOPIC>-<NN> (uppercase topic, two-digit number)."
        )
    missing = REQUIRED_RULE_FIELDS - data.keys()
    for field in sorted(missing):
        errors.append(f"{rule_id}: required field `{field}` is missing.")
    if "type" in data and data["type"] not in VALID_TYPES:
        errors.append(
            f"{rule_id}: type must be one of {sorted(VALID_TYPES)}, got {data['type']!r}."
        )
    if "applies_to" in data and data["applies_to"] not in VALID_APPLIES_TO:
        errors.append(
            f"{rule_id}: applies_to must be one of {sorted(VALID_APPLIES_TO)}, got {data['applies_to']!r}."
        )
    if "severity" in data and data["severity"] not in VALID_SEVERITIES:
        errors.append(
            f"{rule_id}: severity must be one of {sorted(VALID_SEVERITIES)}, got {data['severity']!r}."
        )
    if "summary" in data and not (isinstance(data["summary"], str) and data["summary"].strip()):
        errors.append(f"{rule_id}: summary must be a non-empty string.")
    if "fix_hint" in data and not (
        isinstance(data["fix_hint"], str) and data["fix_hint"].strip()
    ):
        errors.append(f"{rule_id}: fix_hint must be a non-empty string.")
    if "check" in data:
        errors.extend(validate_check(data["check"], rule_id))
    return rule_id, errors


def main(argv: list[str]) -> int:
    if len(argv) > 2:
        print("usage: validate_spec.py [path/to/polished-note-spec.md]", file=sys.stderr)
        return 2
    spec_path = Path(argv[1]) if len(argv) == 2 else Path("polished-note-spec.md")
    if not spec_path.is_file():
        print(f"validate-spec: spec file not found at {spec_path}", file=sys.stderr)
        return 2

    blocks = extract_yaml_blocks(spec_path)
    if not blocks:
        print(
            f"validate-spec: no fenced ```yaml blocks found in {spec_path}.",
            file=sys.stderr,
        )
        return 1

    all_errors: list[str] = []
    seen_rule_ids: dict[str, int] = {}
    for line_number, body in blocks:
        rule_id, errors = validate_rule(body, line_number)
        all_errors.extend(errors)
        if rule_id is not None:
            if rule_id in seen_rule_ids:
                all_errors.append(
                    f"{rule_id}: duplicate rule_id (also defined at line {seen_rule_ids[rule_id]})."
                )
            else:
                seen_rule_ids[rule_id] = line_number

    if all_errors:
        print(f"validate-spec: {len(all_errors)} error(s) in {spec_path}:", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"validate-spec: ok — {len(blocks)} rule block(s) validated in {spec_path}.",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
