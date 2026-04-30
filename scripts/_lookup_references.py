"""Helper for scripts/lookup-references.sh.

Resolves (grade, discipline) -> a consolidated reference text bundle:
  - The CDS categories reference (always)
  - The grade hierarchy reference (always)
  - The bilingual-input reference (always)
  - The job description(s) under references/<discipline>/ matching the grade.
    JT, TL, ST, EN, SE map to a single JD; CL/SC may have multiple variants —
    all matching JDs for that grade prefix are concatenated, with a header
    naming each.

Designed to be lightweight: just reads files and concatenates with section
separators. No model call, no parsing.
"""

import os
import sys

SUPPORTED_DISCIPLINES_V1 = {"development"}
# Canonical hierarchy order from .claude/skills/references/grade-hierarchy-reference.md.
# Tuple (not set) so error messages and any downstream enumeration preserve order.
VALID_GRADES = ("JT", "TL", "ST", "EN", "SE", "CL", "SC")

ALWAYS_INCLUDE = [
    "grade-hierarchy-reference.md",
    "cds-categories-reference.md",
    "feedback-sample-structure-reference.md",
    "job-descriptions-index-reference.md",
    "bilingual-input-reference.md",
]


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(
            "Usage: _lookup_references.py <grade> <discipline> <skills-root>",
            file=sys.stderr,
        )
        return 2

    grade, discipline, skills_root = argv[1:4]

    if grade not in VALID_GRADES:
        print(
            f"Error: invalid --grade '{grade}'. Valid: {', '.join(VALID_GRADES)}",
            file=sys.stderr,
        )
        return 2

    if discipline not in SUPPORTED_DISCIPLINES_V1:
        print(
            f"Error: discipline '{discipline}' not supported in v1. "
            f"Supported: {', '.join(sorted(SUPPORTED_DISCIPLINES_V1))}",
            file=sys.stderr,
        )
        return 2

    refs_dir = os.path.join(skills_root, "references")
    if not os.path.isdir(refs_dir):
        print(f"Error: references dir not found: {refs_dir}", file=sys.stderr)
        return 2

    discipline_dir = os.path.join(refs_dir, discipline)
    if not os.path.isdir(discipline_dir):
        print(
            f"Error: discipline references dir not found: {discipline_dir}",
            file=sys.stderr,
        )
        return 2

    # 1. Always-include references
    sections: list[tuple[str, str]] = []
    for fname in ALWAYS_INCLUDE:
        path = os.path.join(refs_dir, fname)
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                sections.append((f"references/{fname}", f.read()))

    # 2. Job descriptions matching the grade prefix in the discipline folder.
    grade_lower = grade.lower()
    jd_matches: list[str] = []
    for fname in sorted(os.listdir(discipline_dir)):
        if not fname.endswith(".md"):
            continue
        if fname.lower().startswith(f"{grade_lower}-"):
            jd_matches.append(fname)

    if not jd_matches:
        print(
            f"Error: no job description found for grade '{grade}' in discipline "
            f"'{discipline}' under {discipline_dir}",
            file=sys.stderr,
        )
        return 2

    for fname in jd_matches:
        path = os.path.join(discipline_dir, fname)
        with open(path, "r", encoding="utf-8") as f:
            sections.append((f"references/{discipline}/{fname}", f.read()))

    # 3. Emit bundle
    print(f"# References for grade={grade} discipline={discipline}")
    print()
    for label, body in sections:
        print(f"<!-- BEGIN {label} -->")
        print(body.rstrip())
        print(f"<!-- END {label} -->")
        print()

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
