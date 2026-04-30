---
name: feedback
description: Use when generating an evidence-cited CDS feedback draft for a direct report from the manager's daily notes. Accepts `person=<id> range=<start>..<end> mode=<light|promotion>`, runs deterministic preflight + retrieval, then synthesizes the draft via the absorbed cds-feedback skill and writes it under a cycle-id sub-section in the target person's people-note.
---

# /feedback

## Overview

`/feedback` produces a quarterly CDS feedback draft for one direct report from the invoking manager's daily notes. It is the headline value moment of v1: 9 AM to lunch on Monday of review week.

This skill **absorbs the existing `cds-feedback` skill** at `.claude/skills/SKILL.md` as the synthesis core (per AR21). It extends that skill with:

- argument parsing for `person=<id> range=<start>..<end> mode=<light|promotion>`
- a deterministic soft pre-flight (count + unresolved-backlink + silent-omission warnings)
- helper-script-driven retrieval (`scripts/filter-by-range.sh`, `scripts/resolve-backlinks.sh`, `scripts/lookup-references.sh`)
- writing the synthesized draft into `people/<person>.md` under a `## cds-feedback` / `### <cycle-id>` section, never overwriting prior cycles silently
- runtime path guards on read scope (manager-id == note `author`) and write scope (manager-id == people-note `line-manager`)

`light` and `promotion` modes are preserved from the parent skill unchanged in their core synthesis behavior (FR26).

## Invocation

```
/feedback person=diego-rivera range=2026-02-01..2026-04-30 mode=light
```

Optional: `cycle-id=2026-Q2` (defaults to `YYYY-Q<n>` derived from the range end), `force=true` to overwrite an existing same-cycle section.

## Workflow

### Step 1. Parse arguments

Extract `person`, `range`, `mode`, optional `cycle-id`, optional `force` from the user's message. If any required argument is missing or malformed, stop and ask the user to re-invoke with the correct form.

Required:
- `person=<slug>` — must resolve to an existing `people/<slug>.md`
- `range=<start>..<end>` — both ISO dates, `start <= end`
- `mode=<light|promotion>`

If the user did not provide all three, ask concise clarifying questions before continuing — do not guess.

### Step 2. Resolve the invoking manager-id

Run `git config user.email` and map it to a manager-id slug (the local-part before `@`, lowercased, with dots replaced by dashes if your team uses that convention — match it against the `author:` field in your own daily notes).

If `git config user.email` is unset, exit with a clear error: "Refusing to run /feedback: git user.email is not configured. Set it with `git config --global user.email <your-endava-email>` and retry."

### Step 3. Run preflight + retrieval

Invoke the deterministic preflight script:

```bash
uv run python3 .claude/skills/feedback/scripts/preflight.py \
  --person <slug> \
  --range <start>..<end> \
  --mode <light|promotion> \
  --author <manager-id> \
  [--cycle-id <id>]
```

The script:

- Validates `person` exists, `range` parses, `mode` is valid.
- Reads target person's `grade` and `role` from frontmatter; maps `role` to discipline (v1 supports `development` only).
- Calls `scripts/filter-by-range.sh` for the manager's in-range notes.
- Calls `scripts/resolve-backlinks.sh` for each candidate; includes the note in retrieval if the target person is among the resolved backlinks.
- Emits a JSON bundle on stdout with: matched notes (path, date, body, co-referenced persons), unresolved backlinks, silent-omission warnings, derived cycle-id, target grade and discipline.

If the script exits non-zero, surface its stderr to the user and stop.

### Step 4. Show pre-flight summary and confirm

Present the user with:

- Number of in-range notes (candidate set size from the manager's date-range filter)
- Number of matched notes (subset that backlink the target person)
- Any unresolved backlinks across in-range notes (paths + slugs)
- Any silent-omission warnings (e.g., zero matched notes for the target person)

Then ask: "Proceed with synthesis?" If the user says no, exit cleanly without writing anything (FR20: soft warning, not a hard halt; abort returns 0).

If matched count is 0 and the user confirms anyway, the draft will name the gap explicitly — do not refuse.

### Step 5. Load references via lookup-references.sh

```bash
scripts/lookup-references.sh --grade <grade-from-preflight> --discipline development
```

Capture stdout — this is the consolidated reference bundle (CDS categories, grade hierarchy, JD for the target's grade, sample structure, bilingual-input rules). Do not invent grade rules or category definitions; cite this bundle.

### Step 6. Synthesize the draft (LLM phase)

This is the only non-deterministic step. Drive it with the absorbed `cds-feedback` skill prose at `.claude/skills/SKILL.md` — read that file's "Workflow", "Rules", and "Common Patterns" sections and apply them. Concretely:

- **Inputs to the synthesis prompt:** the matched-notes bundle from preflight (each note's path, date, body), the references bundle from lookup-references, the target person's `grade` and `role`, `mode`.
- **Apply absorbed-skill rules verbatim** — particularly:
  - In `light` mode: a couple of short paragraphs per CDS category, balanced strengths and growth areas, formal English.
  - In `promotion` mode: evaluate against the next-grade JD; CDS categories are output structure, not the readiness model. If `grade` is `SC`, state SC is the highest grade and do not evaluate against a higher grade.
  - Do not invent evidence, examples, metrics, or stakeholder reactions.
  - Translate Spanish or mixed-language source phrasing into formal English when drafting.
  - Use `N/A` only when a category is genuinely not applicable; for under-evidenced applicable categories, name the gap.

- **Evidence traceability (FR23, NFR-D3):** every concrete claim must cite the source note as a wikilink, e.g., `[[2026-02-10-daily]]`. Use the matched-note path's basename without extension as the wikilink target. If a claim spans multiple notes, cite each.

- **Explicit gap surfacing (FR24):** if the matched-notes set lacks evidence for a CDS category that would normally be expected at this grade, write a short gap statement under that category, e.g., "*No observed instances of cross-team mentorship in this range — consider capturing one in the next cycle.*" Never silently omit a category.

Produce a single markdown body ready to drop under `### <cycle-id>`. No frontmatter, no top-level `# heading`, no `## cds-feedback` wrapper — `write_feedback.py` adds the structural wrappers. **All internal section headers in the draft must be `####` (H4) or deeper**: the cycle sub-section is `###`, so any `##` or `###` inside the draft would break out of the cycle and contaminate the people-note structure.

Save the draft to a temp file, e.g., `/tmp/feedback-<person>-<cycle-id>.md`.

### Step 7. Show the draft for review

Show the synthesized draft to the user in chat. Highlight any gap statements and any sparse citation density. Ask: "Write this draft into `people/<person>.md` under `### <cycle-id>`?"

If the user rejects, exit 0 without writing anything.

### Step 8. Write the draft

```bash
uv run python3 .claude/skills/feedback/scripts/write_feedback.py \
  --person <slug> \
  --cycle-id <cycle-id> \
  --draft-file <tmp-path> \
  --author <manager-id> \
  [--people-dir people] \
  [--force]
```

The write script:

- Re-asserts the runtime guard: target people-note's `line-manager` must equal the invoking manager-id. Mismatch exits non-zero (NFR-S2, AR12) — never silently degrade to read-only.
- Locates or creates the top-level `## cds-feedback` section.
- If a `### <cycle-id>` sub-section exists and `--force` is not set, exits non-zero with "section already exists; use --force or rename the cycle". Silent overwrite is forbidden (FR25).
- Otherwise appends a fresh `### <cycle-id>` block at the end of the cds-feedback section. Other content in the people-note (profile metadata, prior cycles) is preserved byte-for-byte.

If the script fails, surface its stderr; do not retry blindly.

### Step 9. Confirm to the user

Report: "Wrote `<cycle-id>` feedback to `people/<slug>.md`. Review and refine in Obsidian; commit when ready (this skill does not auto-commit; only `/polish` does)."

## Rules

- **Read-scope guard:** only read notes whose frontmatter `author` matches the invoking manager-id. Enforced by `filter-by-range.sh --author <id>`. Notes by other managers are never included in retrieval.
- **Write-scope guard:** only write to `people/<person>.md` whose frontmatter `line-manager` matches the invoking manager-id. Enforced in `write_feedback.py`.
- **Cycle isolation:** never overwrite an existing `### <cycle-id>` section without `--force`. Even with `--force`, profile metadata and other cycles are preserved.
- **Evidence traceability:** every concrete claim cites the source note via wikilink. Synthesis output without citations is a regression — re-prompt the model.
- **Gap surfacing:** sparse categories get an explicit "no observed instances" line, never silent omission.
- **No fabrication:** the absorbed cds-feedback skill's "do not invent evidence" rule applies verbatim. If matched notes lack evidence, name the gap; do not pad.
- **No auto-commit:** `/feedback` writes the people-note file but does not stage or commit. The manager reviews, refines, and commits manually. Only `/polish` auto-commits.
- **Pre-flight is soft:** zero matched notes is a warning, not a hard halt — the user may proceed and get a draft consisting mostly of gap statements, which is itself a useful signal.

## Failure modes

- `git config user.email` unset → exit 2 with "set git user.email and retry"
- `people/<slug>.md` missing → exit 2 from preflight
- `people/<slug>.md` missing `grade` or `role` → exit 2 from preflight (cannot pick references)
- `role` not mapping to `development` → exit 2 with "v1 supports development discipline only"
- range malformed or `start > end` → exit 2 from preflight
- target person's `line-manager` != current user → exit 2 from write_feedback.py (runtime guard)
- existing `### <cycle-id>` collision → exit 2 from write_feedback.py without `--force`

All failure modes write a human-readable error to stderr (NFR-R5).

## Resources

- `.claude/skills/SKILL.md` — absorbed cds-feedback synthesis core; the source of CDS categories, grade hierarchy, mode behavior, and bilingual rules
- `.claude/skills/feedback/scripts/preflight.py` — deterministic preflight + retrieval orchestrator
- `.claude/skills/feedback/scripts/write_feedback.py` — people-note writer with collision detection and runtime guard
- `scripts/filter-by-range.sh` — date-range + author filter (FR40)
- `scripts/resolve-backlinks.sh` — `[[slug]]` → `people/<slug>.md` resolver (FR41)
- `scripts/lookup-references.sh` — `(grade, discipline)` → references bundle (FR42)
