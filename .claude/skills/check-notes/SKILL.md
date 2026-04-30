---
name: check-notes
description: Use when validating the manager's daily notes for synthesis-readiness. Runs deterministic, rule-based checks loaded from polished-note-spec.md (no LLM-as-judge), producing a per-manager rolling checklist at notes/_pending-validation-<manager-id>.md with wikilinks and plain-English fix suggestions. Supports `--since YYYY-MM-DD` to scope the scan.
---

# /check-notes

## Overview

`/check-notes` scans the invoking manager's daily notes against the rule set in [`polished-note-spec.md`](../../polished-note-spec.md) and writes a checklist of failing notes to `notes/_pending-validation-<manager-id>.md`. Same vault state ⇒ identical checklist (NFR-D2). Adding a new rule = adding a fenced YAML block to the spec — no validator-code change (NFR-M3).

The checklist is gitignored, regenerated on every run, and survives across sessions because it lives in the local working tree (FR16, FR18). Re-running after fixes produces a smaller checklist; running on a clean vault produces an empty checklist (FR17).

The skill never reads or writes files outside the invoking manager's scope:
- **Read scope:** notes whose frontmatter `author` matches the invoking manager-id.
- **Write scope:** `notes/_pending-validation-<manager-id>.md` exclusively.

Both guards are enforced in `check_notes.py` and reinforced by exit-non-zero on attempted violation (NFR-S2, AR12).

## Invocation

```
/check-notes
/check-notes --since 2026-04-01
```

No mandatory arguments. The manager-id is resolved from `git config user.email`. Optional `--since YYYY-MM-DD` restricts the scan.

## Workflow

### Step 1. Resolve manager-id

Run `git config user.email`. Convert to a manager-id slug per the team convention (lowercase ASCII, dots → hyphens). The resulting slug must match the lowercase-hyphenated pattern `^[a-z0-9][a-z0-9-]*$` (per `SPEC-FRONTMATTER-03`).

If `git config user.email` is unset, exit non-zero with: "Refusing to run /check-notes: git user.email is not configured."

### Step 2. Parse arguments

If the user passed `--since`, validate it as `YYYY-MM-DD`. Anything else is invalid and exits non-zero with a clear error.

### Step 3. Run the validator

```bash
uv run python3 .claude/skills/check-notes/scripts/check_notes.py \
  --author <manager-id> \
  [--since YYYY-MM-DD]
```

The validator:

1. Loads every fenced YAML block from `polished-note-spec.md` and keeps the ones with a `rule_id` field. Each rule's `check.kind` selects a flat handler (`regex`, `field_present`, `field_pattern`, `composite`, `wikilink`, `git`).
2. Discovers candidate notes under `notes/` whose frontmatter `author` matches the manager-id (and `date >= --since` if set). Notes by other managers are silently skipped — never read, never flagged.
3. For each note, applies every rule whose `applies_to` matches `daily-note`, `observation`, `body`, or `frontmatter`. (`people-note` rules are out of scope here.)
4. For `SPEC-GIT-01`, runs `git status --porcelain` and `git log --format=%H\ %s` against the file path to detect post-polish manual edits or untracked / unstaged-modified state. Detection does **not** rely on file mtime or frontmatter timestamps.
5. Writes the markdown checklist to `notes/_pending-validation-<manager-id>.md` and prints a summary line on stdout.

If the script exits non-zero, surface the stderr to the user — do not retry blindly. Most failures are spec-malformedness (run `scripts/validate-spec.sh` to check) or missing config files.

### Step 4. Tell the user where to look

The checklist lives at `notes/_pending-validation-<manager-id>.md`. Wikilinks in each entry let the manager click through to the failing note in Obsidian. Each entry includes the `Rule-ID`, severity (ERROR / warning), the rule summary, a one-line fix hint, and a detail line locating the violation.

If `findings_count == 0`, the checklist body says "All notes pass validation." — that's the all-clear signal.

## Rules covered

The validator enforces every fenced YAML rule in `polished-note-spec.md`. As of v1, that includes (rule IDs are stable; new ones may be added without code changes):

- `SPEC-META-01` — composite frontmatter check (author + date)
- `SPEC-FRONTMATTER-01` — daily-note frontmatter shape
- `SPEC-FRONTMATTER-02` — `date` is ISO 8601
- `SPEC-FRONTMATTER-03` — `author` is a manager-id slug
- `SPEC-BEHAVIOR-01` — observation rubric (behavior + context + impact)
- `SPEC-PHRASING-01` — behavior is observable, not interpretive
- `SPEC-PHRASING-02` — third-person, not second-person
- `SPEC-BACKLINK-01` — `[[slug]]` resolves to `people/<slug>.md`
- `SPEC-BILINGUAL-01` — bilingual config sanity (validator-internal)
- `SPEC-EMPTY-01` — feedback section non-empty
- `SPEC-PEOPLE-01` — people-note frontmatter shape (out-of-scope for daily-note scan)
- `SPEC-GIT-01` — post-polish manual edit detection
- `SPEC-COMMIT-01` — polish commit format (out-of-scope for note scan; enforced by /polish at commit time)

## Rules

- **Rule-based, not LLM-judged:** all checks are flat regex / field-presence / pattern / wikilink / composite / git operations. No LLM call. Same vault state ⇒ identical findings (NFR-D2).
- **Read-scope guard:** only notes whose frontmatter `author` matches the invoking manager-id are loaded. Other managers' notes are silently skipped.
- **Write-scope guard:** the validator refuses to write to any path other than `notes/_pending-validation-<manager-id>.md` (basename guard in `check_notes.py`).
- **Rolling checklist:** the file is overwritten on every run. Git history is not used because the file is gitignored — durability comes from the file persisting across sessions in the local working tree.
- **No silent failures (NFR-R5):** every error path (bad `--since`, missing spec, malformed YAML rule, regex compile failure, write-guard violation) exits non-zero with a human-readable stderr line.
- **Adding a rule = editing the spec:** to add a new check, add a fenced YAML block to `polished-note-spec.md` with the schema in `Rule schema`. No code change here unless you introduce a new `check.kind`.

## Failure modes

- `git config user.email` unset → exit 2 from the orchestration step
- spec file missing → exit 2 from `check_notes.py`
- spec contains a rule with malformed regex → that rule emits a synthetic finding `regex compilation failed` so the spec author sees the failure; other rules continue to apply
- write-guard violation (e.g., `--checklist-path` overrides to a foreign manager's file) → exit 2

All failure modes write a human-readable error line to stderr.

## Resources

- `polished-note-spec.md` — single source of truth for rules
- `scripts/validate-spec.sh` — sanity-check the spec independently before running /check-notes
- `.claude/skills/check-notes/scripts/check_notes.py` — the deterministic rule engine and checklist writer
- `config/bilingual-fields.json` — bilingual policy referenced by `SPEC-BILINGUAL-01`
