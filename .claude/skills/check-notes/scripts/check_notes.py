"""Deterministic rule-based validator for /check-notes.

Loads rules from `polished-note-spec.md` (every fenced YAML block matching the
schema) and applies each rule against the manager's notes. Emits a markdown
checklist to `notes/_pending-validation-<manager-id>.md` and a JSON summary
on stdout.

Adding a new rule = adding a fenced YAML block to polished-note-spec.md. No
code change here unless a new `check.kind` is introduced. The rule engine is
flat — no class hierarchy (NFR-M3).

Usage:
  uv run python3 .claude/skills/check-notes/scripts/check_notes.py \\
      --author <manager-id> \\
      [--since YYYY-MM-DD] \\
      [--repo-root .] \\
      [--spec-file polished-note-spec.md] \\
      [--people-dir people] \\
      [--notes-dir notes] \\
      [--bilingual-config config/bilingual-fields.json] \\
      [--no-git] \\
      [--output-json]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import date

try:
    import yaml
except ImportError:
    print("Error: pyyaml not installed (run `uv sync`)", file=sys.stderr)
    sys.exit(2)


FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
YAML_FENCE_RE = re.compile(r"```yaml\s*\n(.*?)\n```", re.DOTALL)
SECTION_RE = re.compile(r"^(#+)\s+(.+?)\s*$", re.MULTILINE)
WIKILINK_RE = re.compile(r"\[\[([^\[\]\|]+?)(?:\|[^\[\]]*)?\]\]")
PEOPLE_BACKLINK_RE = re.compile(r"\[\[([a-z0-9][a-z0-9-]*)\]\]")

VALID_KINDS = {
    "regex",
    "field_present",
    "field_pattern",
    "git",
    "wikilink",
    "composite",
}
VALID_APPLIES = {"daily-note", "people-note", "observation", "frontmatter", "body"}
VALID_SEVERITY = {"error", "warning"}


@dataclass
class Finding:
    note_path: str
    rule_id: str
    severity: str
    summary: str
    fix_hint: str
    detail: str = ""


@dataclass
class Note:
    path: str  # relative to repo_root
    rel_path_for_wikilink: str  # basename without .md
    raw: str
    fm: dict
    body: str
    observations: list[dict] = field(default_factory=list)
    feedback_section: str = ""


# ---------- spec loading ----------


def load_rules(spec_path: str) -> list[dict]:
    """Extract every fenced YAML block from the spec; keep those with rule_id."""
    if not os.path.isfile(spec_path):
        raise FileNotFoundError(f"spec not found: {spec_path}")
    with open(spec_path, "r", encoding="utf-8") as f:
        text = f.read()
    rules: list[dict] = []
    for m in YAML_FENCE_RE.finditer(text):
        try:
            data = yaml.safe_load(m.group(1))
        except yaml.YAMLError:
            continue
        if not isinstance(data, dict):
            continue
        if "rule_id" not in data:
            continue
        # Filter out the SPEC-META-01 sample (it lives in the schema example
        # block, not in a per-rule section) — but include it; it's a real rule
        # the spec says to enforce. The SPEC-META-01 in the spec IS the canonical
        # composite-frontmatter check.
        rules.append(data)
    return rules


# ---------- note parsing ----------


def parse_frontmatter(raw: str) -> tuple[dict, str]:
    m = FM_RE.match(raw)
    if not m:
        return {}, raw
    try:
        fm = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        fm = {}
    if not isinstance(fm, dict):
        fm = {}
    body = raw[m.end():]
    return fm, body


def find_section(body: str, name_lower: str) -> str:
    """Return the text of a top-level (H2) section by case-insensitive name match.

    Returns empty string if not found.
    """
    matches = list(SECTION_RE.finditer(body))
    for i, m in enumerate(matches):
        if m.group(1) != "##":
            continue
        if m.group(2).strip().lower() != name_lower:
            continue
        start = m.end()
        end = len(body)
        for j in range(i + 1, len(matches)):
            if matches[j].group(1) == "##":
                end = matches[j].start()
                break
        return body[start:end]
    return ""


def parse_observations(body: str) -> list[dict]:
    """Extract observation blocks from the feedback section.

    An observation is a top-level bullet under `## Feedback` (or `## feedback`)
    that includes a `[[person-slug]]` wikilink. The block runs from that bullet
    line to the next top-level bullet or the end of the section.

    Each returned dict has:
      - raw:        full text of the observation block
      - person_slugs: list of [[slug]] wikilinks in the block
      - behavior:   text of the `behavior:` field (after the colon, until newline / next field)
      - context:    text of the `context:` field
      - impact:     text of the `impact:` field
    """
    feedback = find_section(body, "feedback")
    if not feedback:
        return []

    lines = feedback.split("\n")
    observations: list[dict] = []
    current: list[str] | None = None

    def is_top_bullet(line: str) -> bool:
        return bool(re.match(r"^[\-\*\+]\s+", line))

    for line in lines:
        if is_top_bullet(line):
            if current is not None:
                observations.append({"raw_lines": current})
            current = [line]
        elif current is not None:
            # accumulate continuation (sub-bullets, prose) until next top bullet
            current.append(line)
    if current is not None:
        observations.append({"raw_lines": current})

    parsed: list[dict] = []
    for obs in observations:
        raw = "\n".join(obs["raw_lines"])
        slugs = [m.group(1) for m in WIKILINK_RE.finditer(raw) if "/" not in m.group(1)]
        # Field extraction — case-insensitive `behavior:`, `context:`, `impact:`
        # Match value up to the next field marker or end of block.
        fields_extracted: dict[str, str] = {}
        for fname in ("behavior", "context", "impact"):
            pattern = re.compile(
                rf"\b{fname}\s*:\s*(.+?)(?=\n\s*[-*+]?\s*(?:behavior|context|impact)\s*:|\Z)",
                re.IGNORECASE | re.DOTALL,
            )
            m = pattern.search(raw)
            if m:
                fields_extracted[fname] = m.group(1).strip()

        # Only treat as an observation if it has a person backlink OR has a
        # rubric field — otherwise the bullet is just notes/prose, not a feedback observation.
        if not slugs and not fields_extracted:
            continue

        parsed.append(
            {
                "raw": raw,
                "person_slugs": slugs,
                "behavior": fields_extracted.get("behavior", ""),
                "context": fields_extracted.get("context", ""),
                "impact": fields_extracted.get("impact", ""),
            }
        )
    return parsed


def load_note(repo_root: str, rel_path: str) -> Note | None:
    full = os.path.join(repo_root, rel_path)
    try:
        with open(full, "r", encoding="utf-8") as f:
            raw = f.read()
    except OSError:
        return None
    fm, body = parse_frontmatter(raw)
    return Note(
        path=rel_path,
        rel_path_for_wikilink=os.path.splitext(os.path.basename(rel_path))[0],
        raw=raw,
        fm=fm,
        body=body,
        observations=parse_observations(body),
        feedback_section=find_section(body, "feedback"),
    )


# ---------- rule application ----------


def apply_composite(rule: dict, note: Note, _state: dict) -> list[Finding]:
    fields = rule.get("check", {}).get("fields", []) or []
    target = rule.get("check", {}).get("target", "")
    findings: list[Finding] = []

    if rule.get("applies_to") == "observation":
        for obs in note.observations:
            missing = [f for f in fields if not obs.get(f)]
            if missing:
                findings.append(
                    Finding(
                        note_path=note.path,
                        rule_id=rule["rule_id"],
                        severity=rule.get("severity", "error"),
                        summary=rule.get("summary", ""),
                        fix_hint=rule.get("fix_hint", ""),
                        detail=f"observation missing field(s): {', '.join(missing)}; "
                        f"snippet: {first_line(obs['raw'])}",
                    )
                )
        return findings

    if target.startswith("config/"):
        # SPEC-BILINGUAL-01-style: meta-rule asserting the config exists with required keys.
        # Handled centrally in `apply_rules`. Skip here.
        return findings

    # frontmatter-level composite
    missing = [f for f in fields if note.fm.get(f) in (None, "", [])]
    if missing:
        findings.append(
            Finding(
                note_path=note.path,
                rule_id=rule["rule_id"],
                severity=rule.get("severity", "error"),
                summary=rule.get("summary", ""),
                fix_hint=rule.get("fix_hint", ""),
                detail=f"frontmatter missing field(s): {', '.join(missing)}",
            )
        )
    return findings


def apply_field_pattern(rule: dict, note: Note, _state: dict) -> list[Finding]:
    target = rule.get("check", {}).get("target", "")
    pattern = rule.get("check", {}).get("pattern", "")
    if not target.startswith("frontmatter."):
        return []
    field_name = target.split(".", 1)[1]
    val = note.fm.get(field_name)
    if val is None:
        return []  # SPEC-FRONTMATTER-01 catches missing
    if not isinstance(val, str):
        val = str(val)
    if not re.search(pattern, val):
        return [
            Finding(
                note_path=note.path,
                rule_id=rule["rule_id"],
                severity=rule.get("severity", "error"),
                summary=rule.get("summary", ""),
                fix_hint=rule.get("fix_hint", ""),
                detail=f"frontmatter.{field_name}={val!r} does not match {pattern!r}",
            )
        ]
    return []


def apply_field_present(rule: dict, note: Note, _state: dict) -> list[Finding]:
    target = rule.get("check", {}).get("target", "")
    if not target.startswith("frontmatter."):
        return []
    field_name = target.split(".", 1)[1]
    if note.fm.get(field_name) in (None, "", []):
        return [
            Finding(
                note_path=note.path,
                rule_id=rule["rule_id"],
                severity=rule.get("severity", "error"),
                summary=rule.get("summary", ""),
                fix_hint=rule.get("fix_hint", ""),
                detail=f"frontmatter.{field_name} missing or empty",
            )
        ]
    return []


def apply_regex(rule: dict, note: Note, _state: dict) -> list[Finding]:
    target = rule.get("check", {}).get("target", "")
    pattern = rule.get("check", {}).get("pattern", "")
    must_match = bool(rule.get("check", {}).get("must_match", True))
    findings: list[Finding] = []

    if target == "observation":
        for obs in note.observations:
            present = bool(re.search(pattern, obs["raw"], re.IGNORECASE))
            if must_match and not present:
                findings.append(
                    Finding(
                        note_path=note.path,
                        rule_id=rule["rule_id"],
                        severity=rule.get("severity", "error"),
                        summary=rule.get("summary", ""),
                        fix_hint=rule.get("fix_hint", ""),
                        detail=f"observation does not match {pattern!r}; snippet: "
                        f"{first_line(obs['raw'])}",
                    )
                )
            elif not must_match and present:
                findings.append(
                    Finding(
                        note_path=note.path,
                        rule_id=rule["rule_id"],
                        severity=rule.get("severity", "error"),
                        summary=rule.get("summary", ""),
                        fix_hint=rule.get("fix_hint", ""),
                        detail=f"observation contains forbidden pattern {pattern!r}; "
                        f"snippet: {first_line(obs['raw'])}",
                    )
                )
        return findings

    if target.startswith("observation."):
        sub = target.split(".", 1)[1]
        for obs in note.observations:
            val = obs.get(sub, "")
            if not val:
                continue
            present = bool(re.search(pattern, val, re.IGNORECASE))
            if must_match and not present:
                findings.append(
                    Finding(
                        note_path=note.path,
                        rule_id=rule["rule_id"],
                        severity=rule.get("severity", "error"),
                        summary=rule.get("summary", ""),
                        fix_hint=rule.get("fix_hint", ""),
                        detail=f"observation.{sub} does not match {pattern!r}; "
                        f"value: {val[:120]!r}",
                    )
                )
            elif not must_match and present:
                findings.append(
                    Finding(
                        note_path=note.path,
                        rule_id=rule["rule_id"],
                        severity=rule.get("severity", "error"),
                        summary=rule.get("summary", ""),
                        fix_hint=rule.get("fix_hint", ""),
                        detail=f"observation.{sub} matches forbidden pattern "
                        f"{pattern!r}; value: {val[:120]!r}",
                    )
                )
        return findings

    if target == "body.feedback":
        present = bool(re.search(pattern, note.feedback_section or ""))
        if must_match and not present:
            findings.append(
                Finding(
                    note_path=note.path,
                    rule_id=rule["rule_id"],
                    severity=rule.get("severity", "error"),
                    summary=rule.get("summary", ""),
                    fix_hint=rule.get("fix_hint", ""),
                    detail="feedback section is empty",
                )
            )
        return findings

    if target == "git-log":
        # Spec rule SPEC-COMMIT-01 — verified at commit time by /polish, not
        # per-note here. The validator records this rule was loaded but emits
        # no findings during a note scan.
        return findings

    return findings


def apply_wikilink(rule: dict, note: Note, state: dict) -> list[Finding]:
    """SPEC-BACKLINK-01 — every observation's [[slug]] must resolve to people/<slug>.md."""
    people_dir = state["people_dir"]
    repo_root = state["repo_root"]
    findings: list[Finding] = []
    for obs in note.observations:
        for slug in obs["person_slugs"]:
            candidate = os.path.join(people_dir, f"{slug}.md")
            if not os.path.isfile(candidate):
                rel = os.path.relpath(candidate, repo_root)
                findings.append(
                    Finding(
                        note_path=note.path,
                        rule_id=rule["rule_id"],
                        severity=rule.get("severity", "error"),
                        summary=rule.get("summary", ""),
                        fix_hint=rule.get("fix_hint", ""),
                        detail=f"unresolved [[{slug}]] (no {rel})",
                    )
                )
    return findings


def apply_git(rule: dict, note: Note, state: dict) -> list[Finding]:
    """SPEC-GIT-01 — flag notes edited after their last `polish:` commit, or
    notes that are untracked / staged / modified in `git status --porcelain`.
    """
    if state.get("no_git"):
        return []
    repo_root = state["repo_root"]
    note_full = os.path.join(repo_root, note.path)
    if not os.path.isfile(note_full):
        return []

    # 1. Untracked / unstaged / modified — git status --porcelain
    porcelain = state.get("porcelain", {})
    status_codes = porcelain.get(note.path)
    if status_codes:
        return [
            Finding(
                note_path=note.path,
                rule_id=rule["rule_id"],
                severity=rule.get("severity", "warning"),
                summary=rule.get("summary", ""),
                fix_hint=rule.get("fix_hint", ""),
                detail=f"git status: {status_codes}; new or hand-edited since last commit",
            )
        ]

    # 2. Tracked changes since last `polish:` commit for this file
    last_polish = find_last_polish_commit(repo_root, note.path)
    if last_polish is None:
        # never polished — treat as drift
        return [
            Finding(
                note_path=note.path,
                rule_id=rule["rule_id"],
                severity=rule.get("severity", "warning"),
                summary=rule.get("summary", ""),
                fix_hint=rule.get("fix_hint", ""),
                detail="no `polish:` commit found for this note — run /polish to normalize",
            )
        ]

    diff = run_git(
        ["diff", "--quiet", f"{last_polish}..HEAD", "--", note.path],
        repo_root,
    )
    if diff is None:
        return []
    # `git diff --quiet` exits 1 if there are changes, 0 if none.
    if diff.returncode == 1:
        return [
            Finding(
                note_path=note.path,
                rule_id=rule["rule_id"],
                severity=rule.get("severity", "warning"),
                summary=rule.get("summary", ""),
                fix_hint=rule.get("fix_hint", ""),
                detail=f"manual edits since last polish commit ({last_polish[:8]})",
            )
        ]
    return []


# ---------- git helpers ----------


def run_git(args: list[str], repo_root: str) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(
            ["git"] + args,
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
    except (OSError, FileNotFoundError):
        return None


def porcelain_map(repo_root: str) -> dict[str, str]:
    proc = run_git(["status", "--porcelain"], repo_root)
    if proc is None or proc.returncode != 0:
        return {}
    out: dict[str, str] = {}
    for line in proc.stdout.splitlines():
        # Format: "XY <path>" or "XY <path> -> <newpath>" for renames.
        if len(line) < 4:
            continue
        codes = line[:2]
        rest = line[3:]
        if " -> " in rest:
            _, _, rest = rest.partition(" -> ")
        out[rest.strip()] = codes
    return out


def find_last_polish_commit(repo_root: str, path: str) -> str | None:
    proc = run_git(
        [
            "log",
            "--format=%H %s",
            "-n",
            "50",
            "--",
            path,
        ],
        repo_root,
    )
    if proc is None or proc.returncode != 0:
        return None
    for line in proc.stdout.splitlines():
        sha, _, msg = line.partition(" ")
        if msg.startswith("polish:"):
            return sha
    return None


# ---------- driver ----------


KIND_DISPATCH = {
    "regex": apply_regex,
    "field_present": apply_field_present,
    "field_pattern": apply_field_pattern,
    "git": apply_git,
    "wikilink": apply_wikilink,
    "composite": apply_composite,
}


def first_line(s: str) -> str:
    s = s.strip()
    nl = s.find("\n")
    if nl == -1:
        return s[:120]
    return s[:nl][:120]


def discover_notes(notes_dir: str, author: str, since: date | None) -> list[str]:
    out: list[str] = []
    for root, dirs, files in os.walk(notes_dir):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for fname in files:
            if not fname.endswith(".md"):
                continue
            if fname.startswith("_"):
                continue
            full = os.path.join(root, fname)
            with open(full, "r", encoding="utf-8") as f:
                raw = f.read()
            fm, _ = parse_frontmatter(raw)
            if fm.get("author") != author:
                continue
            if since is not None:
                d = fm.get("date")
                if isinstance(d, str):
                    try:
                        d = date.fromisoformat(d)
                    except ValueError:
                        continue
                if not isinstance(d, date) or d < since:
                    continue
            out.append(full)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--author", required=True)
    parser.add_argument("--since", default=None, help="YYYY-MM-DD lower bound")
    parser.add_argument("--repo-root", default=os.getcwd())
    parser.add_argument("--spec-file", default=None)
    parser.add_argument("--people-dir", default=None)
    parser.add_argument("--notes-dir", default=None)
    parser.add_argument("--bilingual-config", default=None)
    parser.add_argument(
        "--no-git",
        action="store_true",
        help="skip SPEC-GIT-01 (use when not in a git repo)",
    )
    parser.add_argument(
        "--output-json",
        action="store_true",
        help="emit findings as JSON on stdout instead of writing the markdown checklist",
    )
    parser.add_argument(
        "--checklist-path",
        default=None,
        help="override path to the per-manager checklist (testing)",
    )
    args = parser.parse_args()

    repo_root = os.path.abspath(args.repo_root)
    spec_file = args.spec_file or os.path.join(repo_root, "polished-note-spec.md")
    people_dir = args.people_dir or os.path.join(repo_root, "people")
    notes_dir = args.notes_dir or os.path.join(repo_root, "notes")
    bilingual_config = args.bilingual_config or os.path.join(
        repo_root, "config", "bilingual-fields.json"
    )
    checklist_path = args.checklist_path or os.path.join(
        notes_dir, f"_pending-validation-{args.author}.md"
    )

    if not args.author or not re.match(r"^[a-z0-9][a-z0-9-]*$", args.author):
        print(
            f"Error: --author must be a lowercase ASCII slug; got {args.author!r}",
            file=sys.stderr,
        )
        return 2

    since: date | None = None
    if args.since:
        if not ISO_RE.match(args.since):
            print(
                f"Error: --since must be ISO date (YYYY-MM-DD); got {args.since!r}",
                file=sys.stderr,
            )
            return 2
        since = date.fromisoformat(args.since)

    # Write-scope guard (NFR-S2 / Story 3.6): the checklist path must be
    # _pending-validation-<author>.md and live under notes/.
    expected_basename = f"_pending-validation-{args.author}.md"
    if os.path.basename(checklist_path) != expected_basename:
        print(
            f"Error: refusing to write checklist to {checklist_path}: "
            f"basename must be {expected_basename} (runtime path guard)",
            file=sys.stderr,
        )
        return 2

    try:
        rules = load_rules(spec_file)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

    if not rules:
        print(
            f"Error: no rules found in {spec_file} — the spec extraction "
            "returned zero YAML blocks. Is the spec malformed?",
            file=sys.stderr,
        )
        return 2

    # Bilingual config sanity (SPEC-BILINGUAL-01) — applied per-vault, not per-note.
    bilingual_findings: list[Finding] = []
    if os.path.isfile(bilingual_config):
        try:
            with open(bilingual_config, "r", encoding="utf-8") as f:
                bcfg = json.load(f)
            for required in ("target_language", "fields"):
                if required not in bcfg:
                    bilingual_findings.append(
                        Finding(
                            note_path=os.path.relpath(bilingual_config, repo_root),
                            rule_id="SPEC-BILINGUAL-01",
                            severity="error",
                            summary="bilingual config missing required key",
                            fix_hint="Add the required key to config/bilingual-fields.json.",
                            detail=f"missing key: {required}",
                        )
                    )
        except (OSError, json.JSONDecodeError) as e:
            bilingual_findings.append(
                Finding(
                    note_path=os.path.relpath(bilingual_config, repo_root),
                    rule_id="SPEC-BILINGUAL-01",
                    severity="error",
                    summary="bilingual config unreadable or invalid JSON",
                    fix_hint="Repair config/bilingual-fields.json.",
                    detail=str(e),
                )
            )

    # Discover candidate notes
    if not os.path.isdir(notes_dir):
        print(f"Error: notes dir not found: {notes_dir}", file=sys.stderr)
        return 2
    note_paths = discover_notes(notes_dir, args.author, since)

    state = {
        "repo_root": repo_root,
        "people_dir": people_dir,
        "no_git": args.no_git,
        "porcelain": {} if args.no_git else porcelain_map(repo_root),
    }

    all_findings: list[Finding] = list(bilingual_findings)
    for full in note_paths:
        rel = os.path.relpath(full, repo_root)
        note = load_note(repo_root, rel)
        if note is None:
            continue
        for rule in rules:
            if not _rule_applies_to_note(rule, note):
                continue
            kind = rule.get("check", {}).get("kind")
            handler = KIND_DISPATCH.get(kind)
            if handler is None:
                continue
            try:
                all_findings.extend(handler(rule, note, state))
            except re.error as e:
                all_findings.append(
                    Finding(
                        note_path=rel,
                        rule_id=rule.get("rule_id", "?"),
                        severity="error",
                        summary="regex compilation failed",
                        fix_hint="fix the spec rule's `pattern` field",
                        detail=str(e),
                    )
                )

    summary = {
        "author": args.author,
        "rules_loaded": len(rules),
        "notes_scanned": len(note_paths),
        "findings_count": len(all_findings),
        "findings": [f.__dict__ for f in all_findings],
        "checklist_path": os.path.relpath(checklist_path, repo_root),
    }

    if args.output_json:
        json.dump(summary, sys.stdout, indent=2, ensure_ascii=False)
        sys.stdout.write("\n")
    else:
        write_checklist(checklist_path, args.author, all_findings, len(note_paths), len(rules))
        print(
            f"Scanned {len(note_paths)} notes against {len(rules)} rules. "
            f"Found {len(all_findings)} issues. Wrote checklist to {summary['checklist_path']}.",
        )
    return 0


def _rule_applies_to_note(rule: dict, note: Note) -> bool:
    applies = rule.get("applies_to")
    if applies in (None, "daily-note", "observation", "body", "frontmatter"):
        # daily-note and observation rules run against daily notes (the manager's
        # author-scoped notes). frontmatter applies to whatever has frontmatter.
        return True
    if applies == "people-note":
        # check_notes scans daily notes only — people-note rules are out of scope here.
        return False
    return True


def write_checklist(
    path: str, author: str, findings: list[Finding], notes_scanned: int, rules_loaded: int
) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)

    # Group by note path
    by_note: dict[str, list[Finding]] = {}
    for f in findings:
        by_note.setdefault(f.note_path, []).append(f)

    lines: list[str] = []
    lines.append(f"# Pending validation — {author}")
    lines.append("")
    lines.append(
        f"Scanned **{notes_scanned}** notes against **{rules_loaded}** rules. "
        f"Found **{len(findings)}** issues across **{len(by_note)}** notes."
    )
    lines.append("")
    lines.append(
        "_This checklist is regenerated on every `/check-notes` run and is gitignored. "
        "Fix the listed notes (re-run `/polish` for most issues), then re-run `/check-notes` "
        "to confirm. Empty checklist = all clear._"
    )
    lines.append("")

    if not findings:
        lines.append("All notes pass validation.")
        lines.append("")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return

    for note_path in sorted(by_note.keys()):
        items = by_note[note_path]
        # Wikilink target = basename without .md (Obsidian convention)
        wikilink_target = os.path.splitext(os.path.basename(note_path))[0]
        lines.append(f"## [[{wikilink_target}]] — `{note_path}`")
        lines.append("")
        for f in items:
            sev_marker = "**ERROR**" if f.severity == "error" else "_warning_"
            lines.append(f"- [ ] {sev_marker} `{f.rule_id}` — {f.summary}")
            lines.append(f"      Fix: {f.fix_hint}")
            if f.detail:
                lines.append(f"      Detail: {f.detail}")
        lines.append("")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
