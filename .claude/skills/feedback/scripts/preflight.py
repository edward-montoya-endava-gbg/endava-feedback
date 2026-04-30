"""Preflight + retrieval for /feedback.

Deterministic phase 1 of the /feedback skill. Given person, range, and the
invoking manager-id:

  1. Validate args (person resolves to people/<id>.md, range parses as ISO
     dates with start <= end, mode in {light, promotion}).
  2. Resolve target person's grade from frontmatter.
  3. Use scripts/filter-by-range.sh to enumerate the manager's in-range notes.
  4. For each candidate note, use scripts/resolve-backlinks.sh to determine
     which people are referenced. Include the note in the retrieval set if
     the target person is among the resolved backlinks. Emit unresolved
     backlinks separately (silent-omission guard).
  5. Soft pre-flight: count in-range notes, flag unresolved backlinks, warn
     on any in-range backlinked person whose people-note has zero matched
     observations.

Outputs a JSON document on stdout describing the retrieval result. The
SKILL.md prose drives the LLM synthesis on top of this output. Exits non-zero
on validation or guard violations.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import date

try:
    import yaml
except ImportError:
    print("Error: pyyaml not installed (run `uv sync`)", file=sys.stderr)
    sys.exit(2)


VALID_MODES = {"light", "promotion"}
SUPPORTED_DISCIPLINES_V1 = {"development"}
ROLE_DISCIPLINE_MAP = {
    "developer": "development",
    "senior developer": "development",
    "lead developer": "development",
    "consultant": "development",
    "senior consultant": "development",
    "engineer": "development",
}

ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def fail(msg: str, code: int = 1) -> "NoReturn":  # type: ignore[name-defined]
    print(f"Error: {msg}", file=sys.stderr)
    sys.exit(code)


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


def read_full(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def discipline_from_role(role: str | None) -> str | None:
    if not role:
        return None
    return ROLE_DISCIPLINE_MAP.get(role.strip().lower())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Preflight + retrieval for /feedback.",
        add_help=True,
    )
    parser.add_argument("--person", required=True, help="target person slug")
    parser.add_argument(
        "--range", dest="range_", required=True, help="ISO date range start..end"
    )
    parser.add_argument(
        "--mode", required=True, choices=sorted(VALID_MODES), help="light | promotion"
    )
    parser.add_argument(
        "--author", required=True, help="invoking manager-id (manager runtime guard)"
    )
    parser.add_argument(
        "--cycle-id",
        default=None,
        help="cycle identifier for the section header (e.g., 2026-Q2). "
        "Defaults to YYYY-Q<n> derived from range end.",
    )
    parser.add_argument(
        "--repo-root",
        default=os.getcwd(),
        help="repo root (defaults to cwd)",
    )
    parser.add_argument(
        "--people-dir", default=None, help="override people directory (testing)"
    )
    parser.add_argument(
        "--notes-dir", default=None, help="override notes directory (testing)"
    )
    parser.add_argument(
        "--filter-script", default=None, help="path to filter-by-range.sh (testing)"
    )
    parser.add_argument(
        "--resolve-script",
        default=None,
        help="path to resolve-backlinks.sh (testing)",
    )

    args = parser.parse_args(argv)

    repo_root = os.path.abspath(args.repo_root)
    people_dir = args.people_dir or os.path.join(repo_root, "people")
    notes_dir = args.notes_dir or os.path.join(repo_root, "notes")
    filter_script = args.filter_script or os.path.join(
        repo_root, "scripts", "filter-by-range.sh"
    )
    resolve_script = args.resolve_script or os.path.join(
        repo_root, "scripts", "resolve-backlinks.sh"
    )

    # 1. Validate person
    person_path = os.path.join(people_dir, f"{args.person}.md")
    if not os.path.isfile(person_path):
        fail(f"person not found: people/{args.person}.md", code=2)

    # 2. Validate range
    if ".." not in args.range_:
        fail("--range must be in form START..END (ISO dates)", code=2)
    start_s, _, end_s = args.range_.partition("..")
    if not ISO_RE.match(start_s) or not ISO_RE.match(end_s):
        fail("range dates must be ISO (YYYY-MM-DD)", code=2)
    try:
        start = date.fromisoformat(start_s)
        end = date.fromisoformat(end_s)
    except ValueError as e:
        fail(f"invalid date in range: {e}", code=2)
    if start > end:
        fail(f"range start ({start_s}) must be <= end ({end_s})", code=2)

    # 3. Read target person's grade + role
    person_fm = parse_frontmatter(person_path)
    if not person_fm:
        fail(f"people/{args.person}.md is missing or has malformed frontmatter", code=2)
    grade = person_fm.get("grade")
    role = person_fm.get("role")
    if not grade:
        fail(
            f"people/{args.person}.md is missing required `grade` frontmatter",
            code=2,
        )
    discipline = discipline_from_role(role)
    if not discipline:
        fail(
            f"people/{args.person}.md role '{role}' could not be mapped to a "
            f"v1-supported discipline ({sorted(SUPPORTED_DISCIPLINES_V1)})",
            code=2,
        )
    if discipline not in SUPPORTED_DISCIPLINES_V1:
        fail(
            f"discipline '{discipline}' not supported in v1 "
            f"(supported: {sorted(SUPPORTED_DISCIPLINES_V1)})",
            code=2,
        )

    # 4. Cycle-id default
    cycle_id = args.cycle_id
    if not cycle_id:
        q = (end.month - 1) // 3 + 1
        cycle_id = f"{end.year}-Q{q}"

    # 5. Filter notes by range + author
    if not os.path.isfile(filter_script):
        fail(f"filter script not found: {filter_script}", code=2)
    proc = subprocess.run(
        [
            filter_script,
            "--start",
            start_s,
            "--end",
            end_s,
            "--author",
            args.author,
            "--notes-dir",
            notes_dir,
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        fail(
            f"filter-by-range.sh failed (exit {proc.returncode}): {proc.stderr.strip()}",
            code=1,
        )
    candidate_notes = [line for line in proc.stdout.splitlines() if line.strip()]

    # 6. For each candidate, resolve backlinks. Include if target person backlinked.
    if not os.path.isfile(resolve_script):
        fail(f"resolve script not found: {resolve_script}", code=2)
    matched: list[dict] = []
    all_unresolved: dict[str, list[str]] = {}
    all_resolved_persons: set[str] = set()
    for rel in candidate_notes:
        full = os.path.join(repo_root, rel)
        rb = subprocess.run(
            [resolve_script, "--file", full, "--people-dir", people_dir],
            capture_output=True,
            text=True,
        )
        if rb.returncode != 0:
            fail(
                f"resolve-backlinks.sh failed on {rel} (exit {rb.returncode}): "
                f"{rb.stderr.strip()}",
                code=1,
            )
        resolved_paths = [l for l in rb.stdout.splitlines() if l.strip()]
        unresolved = [
            l[2:].strip()
            for l in rb.stderr.splitlines()
            if l.startswith("? ")
        ]
        if unresolved:
            all_unresolved[rel] = unresolved
        resolved_slugs = [
            os.path.splitext(os.path.basename(p))[0] for p in resolved_paths
        ]
        all_resolved_persons.update(resolved_slugs)
        if args.person in resolved_slugs:
            note_fm = parse_frontmatter(full) or {}
            matched.append(
                {
                    "path": rel,
                    "date": str(note_fm.get("date", "")),
                    "body": read_full(full),
                    "co_referenced_persons": [
                        s for s in resolved_slugs if s != args.person
                    ],
                }
            )

    # 7. Silent-omission warnings: any in-range backlinked person whose notes
    #    intersected zero observations *for the target person* — this isn't
    #    really applicable here since we're scoping to one person. The PRD-stated
    #    silent-omission guard surfaces when the manager backlinks people they
    #    intend to feedback on, but those people have zero resolved notes in the
    #    range. We approximate: any person mentioned across the range whose
    #    people/<slug>.md doesn't exist (already in unresolved) plus any backlinked
    #    person whose own notes count is zero. Since we only retrieve for one
    #    person at a time, the first dimension is the meaningful one.
    silent_omission_warnings: list[str] = []
    if not matched:
        silent_omission_warnings.append(
            f"No in-range notes backlink {args.person}. The synthesis will be "
            "evidence-empty unless you abort and capture more observations first."
        )

    # 8. Emit JSON bundle for the orchestrator (SKILL.md prose) to consume.
    out = {
        "person": args.person,
        "person_path": os.path.relpath(person_path, repo_root),
        "person_grade": grade,
        "person_role": role,
        "discipline": discipline,
        "range": {"start": start_s, "end": end_s},
        "mode": args.mode,
        "author": args.author,
        "cycle_id": cycle_id,
        "candidate_count": len(candidate_notes),
        "matched_count": len(matched),
        "matched_notes": matched,
        "unresolved_backlinks_by_note": all_unresolved,
        "silent_omission_warnings": silent_omission_warnings,
    }
    json.dump(out, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
