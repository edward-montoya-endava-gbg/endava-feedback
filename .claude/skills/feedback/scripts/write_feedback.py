"""Write a synthesized feedback draft into people/<person>.md.

Appends the draft under a top-level `## cds-feedback` section, in a sub-section
named `### <cycle-id>` (e.g., `### 2026-Q2`). Refuses to overwrite an existing
same-cycle section unless --force is set.

Inputs:
  --person       slug
  --cycle-id     e.g. 2026-Q2
  --draft-file   path to the synthesized draft (markdown body — no frontmatter)
  --author       invoking manager-id (runtime guard: must equal the line-manager
                 in the people-note frontmatter)
  --people-dir   override (testing)
  --force        permit overwriting an existing same-cycle section

Exit:
  0 — written
  2 — invalid arguments / collision without --force / guard violation
"""

import argparse
import os
import re
import sys

try:
    import yaml
except ImportError:
    print("Error: pyyaml not installed (run `uv sync`)", file=sys.stderr)
    sys.exit(2)


FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
SECTION_RE = re.compile(r"^(##+)\s+(.*?)\s*$")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--person", required=True)
    parser.add_argument("--cycle-id", required=True)
    parser.add_argument("--draft-file", required=True)
    parser.add_argument("--author", required=True)
    parser.add_argument("--people-dir", default="people")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    if not os.path.isdir(args.people_dir):
        print(f"Error: people dir not found: {args.people_dir}", file=sys.stderr)
        return 2

    person_path = os.path.join(args.people_dir, f"{args.person}.md")
    if not os.path.isfile(person_path):
        print(f"Error: people/{args.person}.md not found", file=sys.stderr)
        return 2

    if not os.path.isfile(args.draft_file):
        print(f"Error: draft-file not found: {args.draft_file}", file=sys.stderr)
        return 2

    with open(person_path, "r", encoding="utf-8") as f:
        original = f.read()

    fm_m = FM_RE.match(original)
    if not fm_m:
        print(
            f"Error: people/{args.person}.md is missing YAML frontmatter; refusing to write",
            file=sys.stderr,
        )
        return 2
    try:
        fm = yaml.safe_load(fm_m.group(1)) or {}
    except yaml.YAMLError as e:
        print(f"Error: malformed frontmatter in people/{args.person}.md: {e}", file=sys.stderr)
        return 2

    # Runtime guard: only the line-manager may write feedback into this person's
    # people-note. Mismatch is a hard fail (NFR-S2).
    line_manager = fm.get("line-manager")
    if not line_manager:
        print(
            f"Error: people/{args.person}.md missing `line-manager` frontmatter; "
            "refusing to write (runtime path guard)",
            file=sys.stderr,
        )
        return 2
    if line_manager != args.author:
        print(
            f"Error: people/{args.person}.md line-manager is '{line_manager}', "
            f"not current user '{args.author}'. Refusing to write (runtime path guard).",
            file=sys.stderr,
        )
        return 2

    with open(args.draft_file, "r", encoding="utf-8") as f:
        draft = f.read().rstrip() + "\n"

    body = original[fm_m.end():]
    fm_text = original[: fm_m.end()]

    # Find or create the top-level `## cds-feedback` section.
    lines = body.split("\n")
    cds_start = None
    cds_end = None  # exclusive
    next_h2_after_cds = None
    for i, line in enumerate(lines):
        if cds_start is None:
            m = SECTION_RE.match(line)
            if m and m.group(1) == "##" and m.group(2).strip().lower() == "cds-feedback":
                cds_start = i
        else:
            m = SECTION_RE.match(line)
            if m and m.group(1) == "##":
                next_h2_after_cds = i
                break

    if cds_start is None:
        # Append a fresh `## cds-feedback` block at end of file.
        # Ensure exactly one blank line before it.
        body_clean = body.rstrip() + "\n\n"
        block = (
            f"## cds-feedback\n\n"
            f"### {args.cycle_id}\n\n"
            f"{draft}"
        )
        new_body = body_clean + block
        write_back(person_path, fm_text + new_body)
        print(
            f"Wrote {args.cycle_id} feedback to {person_path} "
            f"(new ## cds-feedback section)"
        )
        return 0

    cds_block_end = next_h2_after_cds if next_h2_after_cds is not None else len(lines)
    cds_block = lines[cds_start:cds_block_end]

    # Look for an existing `### <cycle-id>` sub-section.
    target_header = f"### {args.cycle_id}"
    sub_start = None
    sub_end = None
    for j, line in enumerate(cds_block):
        m = SECTION_RE.match(line)
        if m and m.group(1) == "###" and m.group(2).strip() == args.cycle_id:
            sub_start = j
            # find next ### within block, or end of block
            for k in range(j + 1, len(cds_block)):
                m2 = SECTION_RE.match(cds_block[k])
                if m2 and m2.group(1) in ("##", "###"):
                    sub_end = k
                    break
            if sub_end is None:
                sub_end = len(cds_block)
            break

    if sub_start is not None and not args.force:
        print(
            f"Error: ### {args.cycle_id} section already exists for {args.person}; "
            "use --force or rename the cycle to proceed",
            file=sys.stderr,
        )
        return 2

    new_sub = [target_header, ""] + draft.rstrip().split("\n") + [""]

    if sub_start is not None:
        # Replace the existing sub-section.
        new_cds_block = cds_block[:sub_start] + new_sub + cds_block[sub_end:]
    else:
        # Insert at end of cds-feedback block, before next H2 (or end).
        # Trim trailing blank lines off cds_block before appending the new sub.
        trimmed = list(cds_block)
        while trimmed and trimmed[-1].strip() == "":
            trimmed.pop()
        new_cds_block = trimmed + [""] + new_sub

    new_lines = lines[:cds_start] + new_cds_block + lines[cds_block_end:]
    new_body = "\n".join(new_lines)
    if not new_body.endswith("\n"):
        new_body += "\n"

    write_back(person_path, fm_text + new_body)
    action = "overwrote" if sub_start is not None else "appended"
    print(f"Wrote {args.cycle_id} feedback to {person_path} ({action} sub-section)")
    return 0


def write_back(path: str, content: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


if __name__ == "__main__":
    sys.exit(main())
