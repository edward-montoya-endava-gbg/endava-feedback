---
name: polish
description: Use when the user runs `/polish <path/to/note.md>` to normalize a daily note against polished-note-spec.md. Restructures observations to the behavior + context + impact rubric, normalizes bilingual phrasing per config/bilingual-fields.json, presents a word-level diff for review, and on explicit confirmation replaces the note in place and auto-commits with a `polish:` prefix scoped to the single file.
---

# /polish

Normalize a daily note against [polished-note-spec.md](../../../polished-note-spec.md). Replaces the raw note in place after explicit user confirmation, then auto-commits the polished version. Git history is the raw → polished audit trail.

## When to use this skill

Trigger only when the user explicitly runs `/polish <path>` or asks to "polish" a specific daily note. Do NOT auto-trigger on file open, save, or any other event. The user is the only initiator.

## Inputs

- `note_path` — relative or absolute path to a daily note in `notes/`. If the user does not provide a path, ask for one before doing anything else.

## Workflow

Follow these steps in order. Each step has a deterministic primitive (helper script) where determinism matters; the LLM step is the rewrite itself. NFR-D1's "structural variance is a violation" bar is enforced by the rubric (every observation must have explicit `behavior`, `context`, `impact`) and by the diff-confirm step (the user reviews and rejects any structurally suspect rewrite before it lands). Lexical variance is allowed by NFR-D1. See [Determinism notes](#determinism-notes-nfr-d1) for the v1 enforcement story and what is intentionally NOT enforced via decoding parameters.

### 1. Resolve manager-id and enforce the author guard (FR12, NFR-S2)

Run the author guard. This single call resolves the current user via `git config user.email` and asserts the note's frontmatter `author` matches:

```bash
uv run python .claude/skills/polish/scripts/author_guard.py --action polish "$note_path"
```

- Exit code 0 → the guard passes; stdout is the resolved manager-id slug. Continue to step 2.
- Exit code 1 → the guard failed. The script has already printed a human-readable error on stderr (e.g., "Refusing to polish: note author 'diego-rivera' does not match current user 'sofia-gomez'."). Surface that exact message to the user and STOP. Do not proceed.

### 2. Parse the note (FR5, Story 2.1)

```bash
uv run python .claude/skills/polish/scripts/parse_note.py "$note_path"
```

The script returns JSON with `frontmatter`, `sections` (keyed by H2 heading), `raw_body`, and `issues`. Read the JSON.

- If `issues` is non-empty (missing frontmatter fields, missing `## Feedback` section, etc.), surface each issue verbatim to the user and STOP. Do not attempt to polish a structurally broken note — let the user fix it first or run `/check-notes` for a full report.
- Otherwise continue with the parsed structure as input to the rewrite.

### 3. Read the spec and bilingual config

Load these as prompt context — they are the rules the polish must conform to:

- [`polished-note-spec.md`](../../../polished-note-spec.md) — the prose for every Rule-ID. Pay particular attention to:
  - **SPEC-BEHAVIOR-01** (rubric: behavior + context + impact, three explicit fields per observation)
  - **SPEC-PHRASING-01** (no `seems` / `appears` / `looks` / `feels` in `behavior`)
  - **SPEC-PHRASING-02** (no second-person `you` / `your`)
  - **SPEC-BACKLINK-01** (every named person needs `[[person-slug]]` resolving to `people/<slug>.md`)
  - **SPEC-BILINGUAL-01** (normalize per `config/bilingual-fields.json`; preserve meaning; do not embellish)
  - **SPEC-EMPTY-01** (refuse to polish an empty note)
- [`config/bilingual-fields.json`](../../../config/bilingual-fields.json) — per-field policy (`english_only` / `mixed_allowed`); `target_language` (en in v1); `spanish_fragment_patterns` for detection; `translation_examples` for tone calibration.
- [`feedback-guidelines.md`](../../../feedback-guidelines.md) §"A worked example" — concrete raw → polished example. Use as a calibration anchor for how aggressively to restructure.
- [`.claude/skills/references/bilingual-input-reference.md`](../../references/bilingual-input-reference.md) — translation policy (preserve meaning, ask before disambiguating).

### 4. Restructure observations to the rubric (FR11, Story 2.2)

For every observation in the `## Feedback` section:

1. Identify the underlying observation. Each markdown bullet (or paragraph) is one observation. Do NOT split or merge observations.
2. Extract or write three fields:
   - **behavior** — what the person did, observable verb, third-person.
   - **context** — when/where/which meeting; anchor with the daily note's `date` from frontmatter.
   - **impact** — the so-what; downstream effect or surfaced opportunity.
3. If the raw observation is missing one or more fields and you cannot infer them honestly from surrounding context, **ask the user** rather than fabricating. Single-line clarifying question, then resume.
4. Move any interpretation verbs (`seems`, `appears`, `looks`, `feels`) out of `behavior`. The inference, if it has merit, becomes part of `impact` tied to a concrete consequence ("→ Diego now owns X" instead of "Diego seemed engaged").
5. Rewrite second-person phrasing in third person ("your team" → "the team"; "during your leave" → "during a period of leadership coverage").
6. Add `[[person-slug]]` backlinks for every named teammate. Use `scripts/resolve-backlinks.sh` to confirm slugs resolve to existing `people/<slug>.md`. If a slug does not resolve, ask the user whether to create the people-note or correct the slug — do not silently emit an unresolved backlink.

Output canonical form (markdown, ≤2 levels of nesting per observation):

```markdown
- [[person-slug]] — <short title>
  - behavior: <observable third-person sentence>
  - context: <when/where/which meeting; include the date>
  - impact: <so-what; downstream effect>
```

The original evidence content MUST be preserved — no fabricated examples, no dropped observations, no merged observations (FR8 acceptance criterion).

### 5. Normalize bilingual input (FR10, Story 2.3)

Walk every field in the polished output. For each field, look up its policy in `config/bilingual-fields.json`:

- `english_only` policy → translate any Spanish-language fragment into English using the bilingual reference. Preserve meaning, do not embellish (`propone mejoras` → `proposes improvements`, NEVER `championed transformative initiatives`).
- `mixed_allowed` policy → still normalize to `target_language` (en in v1) for polished output; managers can re-add Spanish before polish, not after.

If a Spanish fragment is genuinely ambiguous, ask a one-line clarifying question rather than guessing.

Frontmatter fields like `author`, `date`, `grade` are `english_only` per config and never translated; they are slugs / dates / codes.

### 6. Reconstruct the polished file

Compose the final polished file as:

```markdown
---
<original frontmatter, unchanged except for an added `polished: <ISO timestamp>` line>
---

## Description
<polished description — bilingual normalization applied>

## Feedback
<polished observations under the rubric, one per bullet>
```

- Frontmatter `author`, `date`, and any other manager-supplied keys are PRESERVED byte-for-byte.
- A `polished: <UTC ISO 8601 timestamp>` field MAY be added to frontmatter as a marker. (Optional — useful for `/check-notes` heuristics; not load-bearing — the post-polish edit detection uses git history, not this field.)
- Sections other than `## Description` and `## Feedback` (if any — e.g., `## TODOs`) are PRESERVED verbatim and not restructured.

Hold the polished body in memory. **Do not write to disk yet.**

### 7. Render the diff (FR6, Story 2.4)

Pipe the polished body through `render_diff.py` against the original file:

```bash
echo "$polished_body" | uv run python .claude/skills/polish/scripts/render_diff.py --original "$note_path" --polished -
```

The script outputs a fenced ```diff block: word-level granularity, unchanged regions of >16 tokens collapsed to `@@ … @@`, changed regions expanded with `+`/`-`/` ` prefixes.

Display the diff in chat verbatim. Below the diff, list the rule IDs that drove material changes (e.g., "Rules applied: SPEC-BEHAVIOR-01, SPEC-PHRASING-01, SPEC-BILINGUAL-01"). This helps the user audit the polish at a glance.

If the diff is `(no change)`, tell the user "Note is already polished — no changes needed" and exit 0 without writing or committing.

### 8. Confirm or reject (FR7, Story 2.5)

Ask the user: **"Apply this polish? (yes / no)"**

- Any response other than an explicit affirmative (`yes`, `y`, `confirm`, `apply`, `do it`) → exit non-zero. Do NOT write the file. Do NOT commit. Tell the user the polish was discarded and the note is unchanged.
- Explicit affirmative → continue to step 9.

The bar is "explicit confirmation". Silence, ambiguity, "looks ok I guess" — all reject. The point of this step is to never silently overwrite a manager's note.

### 9. Write in place (FR8, Story 2.5)

Write the polished body to `note_path`, overwriting the original. After this step git history (uncommitted) is the only record of the original — that is by design (NFR-R3: rollback via `git revert`).

Use the Write tool with the full polished file content. Do not append, do not patch — overwrite.

### 10. Auto-commit with scoped path (FR9, Story 2.6, SPEC-COMMIT-01)

```bash
uv run python .claude/skills/polish/scripts/commit_polish.py "$note_path"
```

The script does, in order:
1. `git rev-parse --show-toplevel` to resolve the repo root.
2. `git add -- <repo-relative-path>` (NEVER `git add .` or `git add -A`).
3. `git commit -m "polish: <basename>" -- <repo-relative-path>` so the commit only contains that file even if other paths happen to be staged.

If the commit fails (dirty index in a way that interferes, no git user configured, hook rejection, etc.), the script unstages the file via `git reset HEAD -- <path>` and exits non-zero with a clear error. Surface the error verbatim to the user. The working-tree polish remains — the user can re-attempt the commit by hand.

On success, surface the commit summary line to the user and announce the polish is complete.

## Failure modes — exits and messages

Every failure path exits non-zero with a human-readable stderr message (NFR-R5). The skill MUST never silently fail. Concrete cases:

| Failure | Where | Exit message |
|---|---|---|
| Note path missing or doesn't exist | step 1 | `polish: file not found: <path>` |
| Frontmatter author mismatch | step 1 | `Refusing to polish: note author '<other-id>' does not match current user '<my-id>'.` |
| Git unconfigured | step 1 | `manager_id: git config user.email is unset — run \`git config user.email …\`` |
| Note has no frontmatter | step 2 | `parse_note: Note is missing YAML frontmatter delimited by \`---\` lines …` |
| Note missing `## Feedback` section | step 2 | `parse_note: missing \`## Feedback\` section — daily notes must contain a Feedback section.` |
| Empty Feedback section (SPEC-EMPTY-01) | step 4 | `polish: refusing to polish empty note — add at least one observation or delete the file.` |
| Backlink slug doesn't resolve | step 4 | `polish: backlink \`[[<slug>]]\` does not resolve to an existing people/<slug>.md — create the people-note first or correct the slug.` (Ask the user to choose; do not auto-proceed.) |
| User declines confirmation | step 8 | `polish: discarded — note is unchanged.` (Exit 1 per Story 2.5 acceptance criterion: "exits non-zero without modifying any file or making any commit".) |
| Git commit fails | step 10 | `commit_polish: git commit failed: <git stderr>` (working copy left polished, user can retry manually). |

## Determinism notes (NFR-D1)

NFR-D1's commitment is **structural** determinism, not lexical: across consecutive `/polish` runs on the same input, the set of rubric fields per observation, observation ordering, and CDS-category mapping must match. Word-level lexical variance is explicitly acceptable.

What enforces that bar in v1:

- **The rubric** ([SPEC-BEHAVIOR-01](../../../polished-note-spec.md#spec-behavior-01--observation-rubric-behavior--context--impact)). The skill is required to emit `behavior`, `context`, `impact` for every observation; absence is a `/check-notes` failure on the polished output.
- **The diff-confirm step** (Story 2.5). The user sees a word-level diff before any write and rejects structurally suspect rewrites. This is the v1 safety net for the determinism bar — if a low-temperature decode silently rephrased the same content lexically, the user would still confirm; if it restructured an observation, the user would catch it in the diff and reject.
- **Helper scripts** (`parse_note.py`, `render_diff.py`, `commit_polish.py`, `author_guard.py`, `manager_id.py`) are fully deterministic — they have no LLM calls.

What is **not** enforced in v1: decoding parameters (temperature, top-p, structured output). Claude Code does not currently expose per-skill decoding-parameter controls in `.claude/settings.json` or in skill frontmatter — there is no harness path to assert "/polish runs at temperature 0" the way PRD AR10 / NFR-D1 prose suggests. The prose stands as the **directional commitment** (Sonnet's default decoding for restructure-style tasks is conservative enough that observed structural variance has been within the diff-confirm safety net during testing); if Claude Code later exposes per-skill decoding controls, swap this section's "what enforces" list to call those out and tighten the bar.

If determinism regressions surface in the v1 retrospective (NFR-D1 failure observed across ≥5 runs on a fixture note), the v1.1 fix path is whichever of these is available at that point: per-skill decoding parameters in settings.json, structured-output schemas in SKILL.md frontmatter, or model swap to a more deterministic backbone.

## Resources

- [`scripts/parse_note.py`](./scripts/parse_note.py) — note parser (frontmatter + sections + early issue detection).
- [`scripts/manager_id.py`](./scripts/manager_id.py) — git user.email → manager-id slug.
- [`scripts/author_guard.py`](./scripts/author_guard.py) — frontmatter-author runtime path guard.
- [`scripts/render_diff.py`](./scripts/render_diff.py) — word-level diff with collapse-by-default presentation.
- [`scripts/commit_polish.py`](./scripts/commit_polish.py) — scoped `git add` + `git commit` with `polish:` prefix.

## Cross-references

- [`polished-note-spec.md`](../../../polished-note-spec.md) — the rules this skill enforces.
- [`feedback-guidelines.md`](../../../feedback-guidelines.md) — worked raw → polished example.
- [`config/bilingual-fields.json`](../../../config/bilingual-fields.json) — bilingual normalization config.
- [`CLAUDE.md`](../../../CLAUDE.md) — runtime guard rails this skill enforces alongside the others.
