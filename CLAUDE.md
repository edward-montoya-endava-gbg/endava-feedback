# CLAUDE.md — Project Context for Claude Code

This file is read by Claude Code as project context on every invocation in this repo. It is the AI-facing guard rail document. **Humans should read [`README.md`](./README.md) first** — it has the bootstrap sequence, master index, and changelog. This file is short on purpose.

---

## Project shape (one paragraph)

This is the **cds-feedback-generator** vault — an Obsidian-compatible repository hosting daily observations (`notes/`), people-notes (`people/`), and three Claude Code skills (`/polish`, `/check-notes`, `/feedback`) that let Endava line managers turn raw daily notes into evidence-cited CDS feedback drafts. Four managers share the vault; manager attribution is content-level (frontmatter `author`), not folder-level.

---

## Runtime guard rails — assert before write

All three skills MUST enforce a **runtime path guard** before any file write or commit. The guard is convention-enforced (not platform-ACL). Two flavors exist because daily notes and people-notes are scoped by different frontmatter fields:

- **`frontmatter.author` guard** — used by `/polish` and `/check-notes` against `notes/*.md`. Daily notes carry `author: <manager-id>`; the guard asserts that `author` matches the current user.
- **`frontmatter.line-manager` guard** — used by `/feedback` against `people/*.md`. Per the [people/ purity rule](#people-purity-rule) and AR8, people-notes MUST NOT carry an `author` field. The next-best content-level scoping field is `line-manager`. The guard asserts that `line-manager` matches the current user before writing into the target person's `## cds-feedback / ### <cycle-id>` section.

Both flavors share the same skeleton:

```text
1. Resolve current_manager_id from `git config user.email` (slug derived deterministically; see .claude/skills/polish/scripts/manager_id.py).
2. Read the target file's YAML frontmatter; extract the field that scopes this skill (`author` for notes/, `line-manager` for people/).
3. If that field != current_manager_id: exit 1 with stderr message
   "Refusing to <action>: note <field> '<other>' does not match current user '<me>'."
4. Only proceed to write / commit when the assertion passes.
```

Per-skill scope:

- `/polish` — uses the `frontmatter.author` guard. Refuses to polish a note whose `author` does not match the current user (see [SPEC-FRONTMATTER-03](./polished-note-spec.md#spec-frontmatter-03--daily-note-frontmatter-shape) and FR12, NFR-S2). Writes only to that note. Commits with scoped `git add <path>`.
- `/check-notes` — uses the `frontmatter.author` guard. Reads only `notes/*.md` whose `author` matches; writes only to `notes/_pending-validation-<current-manager-id>.md` (any other path under that pattern is a guard violation).
- `/feedback` — uses BOTH guards. **Read scope**: only `notes/*.md` whose `frontmatter.author` matches the current user (same as `/check-notes`). **Write scope**: only the target `people/<id>.md` whose `frontmatter.line-manager` matches the current user, and only inside that file's `## cds-feedback / ### <cycle-id>` section — never elsewhere in the people-note. The `line-manager` field is the load-bearing write-scope key for `/feedback` because people-notes have no `author` field per AR8 / the people/ purity rule.

**No silent failures** ([NFR-R5](./_bmad-output/planning-artifacts/cds-feedback-generator/PRD.md#reliability)). Every guard violation exits non-zero with a human-readable error on stderr.

---

## people/ purity rule

`people/<person-slug>.md` files are shared across all four managers. They MUST NOT carry an `author` field (that field is reserved for daily notes); the file does not get re-attributed when a direct report transfers between managers, so transfers are no-ops at the people-note level. The "who managed this person on a given day" relationship is a property of each daily note's `frontmatter.author`, not of the people-note.

The `line-manager` frontmatter field on a people-note records who manages the person *now*. It is:

- **Load-bearing for `/feedback` write-scope** — `/feedback` asserts `line-manager == current-manager-id` before writing into the target's `## cds-feedback / ### <cycle-id>` section. People-notes have no `author` field per AR8, so `line-manager` is the only content-level scoping field available for the write guard.
- **Not load-bearing** for retrieval scope (which uses `notes/*.md` `author`), for cross-manager read access (all four managers can read all `people/*.md`), or for historical attribution (the `[[YYYY-MM-DD]]` citations in prior-cycle drafts carry their own author trail via the cited daily note's frontmatter).
- Updated when the manager-of-record changes. Out-of-date `line-manager` is a transfer-bookkeeping issue, not a security issue: the worst case is `/feedback` refuses to write until the field is corrected, which is the desired failure mode (NFR-R5).

When `/feedback` writes a draft into a people-note, it writes only the `## cds-feedback / ### <cycle-id>` section. The profile and prior-cycle history MUST be preserved byte-for-byte.

---

## Python policy — UV only

All Python invocations go through `uv run` (see [`pyproject.toml`](./pyproject.toml)). Dependencies in v1 are stdlib + `pyyaml`. **Do not introduce additional Python dependencies** without an explicit PR scope-change discussion. No Node, Go, Rust, or other runtimes (AR4).

Bash + standard Unix tools (grep, awk, sed, git) are the right answer for trivial scripts; reach for Python only when YAML / JSON parsing or non-trivial logic makes bash hostile.

---

## Determinism — `/polish` structural-determinism enforcement

NFR-D1's bar is **structural**: across consecutive `/polish` runs on the same input the rubric-field set, observation ordering, and CDS-category mapping must match. Word-level lexical variance is acceptable.

**v1 enforcement story** — the bar is met by:

1. **The rubric** ([SPEC-BEHAVIOR-01](./polished-note-spec.md#spec-behavior-01--observation-rubric-behavior--context--impact)) — every observation must emit `behavior`, `context`, `impact`; missing fields fail `/check-notes`.
2. **The diff-confirm step** (FR6/FR7) — the user reviews a word-level diff and rejects structurally suspect rewrites before any write. This is the actual v1 safety net.
3. **Auto-commit + git history** ([NFR-R3](./_bmad-output/planning-artifacts/cds-feedback-generator/PRD.md#reliability)) — every polish lands as a `polish:`-prefixed commit, reversible via `git revert`.

**What is NOT enforced**: decoding parameters (temperature, top-p, structured output). PRD AR10 / NFR-D1 prose says "/polish runs at temperature 0", but Claude Code does not expose per-skill decoding controls in `.claude/settings.json` or skill frontmatter in v1. The PRD prose stands as the **directional commitment**; the actual enforcement is the rubric + diff-confirm pair above. See [`.claude/skills/polish/SKILL.md` § Determinism notes](./.claude/skills/polish/SKILL.md#determinism-notes-nfr-d1) for the longer rationale and the v1.1 fix paths.

`/check-notes` is **rule-based, not LLM-as-judge**. Same vault state, same checklist. The validator is flat regex / JSON-schema rules driven by [polished-note-spec.md](./polished-note-spec.md) — adding a new rule means adding a fenced YAML block, not refactoring code (NFR-M3).

`/feedback` is not deterministic in wording but is **evidence-traceable**: every claim cites the source observation by reference, gaps are named explicitly.

---

## Scoped pointers (this file does not duplicate content)

- [`polished-note-spec.md`](./polished-note-spec.md) for the normative rule set, Rule-IDs, and the validator's input format — this file does NOT repeat rule prose.
- [`feedback-guidelines.md`](./feedback-guidelines.md) for the manager-onboarding companion with worked examples — this file does NOT repeat guidelines.
- [`README.md`](./README.md) for the human bootstrap sequence, master index of all docs, and changelog — this file does NOT repeat onboarding steps.
- [`config/bilingual-fields.json`](./config/bilingual-fields.json) for per-field bilingual policy — referenced by [SPEC-BILINGUAL-01](./polished-note-spec.md#spec-bilingual-01--bilingual-fields-and-target-language).
- [`.claude/skills/polish/SKILL.md`](./.claude/skills/polish/SKILL.md), [`.claude/skills/check-notes/SKILL.md`](./.claude/skills/check-notes/SKILL.md), [`.claude/skills/feedback/SKILL.md`](./.claude/skills/feedback/SKILL.md) for the three user-facing slash commands; the `/feedback` orchestrator delegates synthesis to the absorbed core at [`.claude/skills/SKILL.md`](./.claude/skills/SKILL.md) (FR26, AR21).
- [`_bmad-output/planning-artifacts/cds-feedback-generator/PRD.md`](./_bmad-output/planning-artifacts/cds-feedback-generator/PRD.md) and [`epics.md`](./_bmad-output/planning-artifacts/cds-feedback-generator/epics.md) for full requirements / acceptance criteria when context is needed.

Cross-doc reference style is **scoped pointer**: link plus one-clause "what you'll find". Vague "see also" links are forbidden because they hide silent divergence ([AR18](./_bmad-output/planning-artifacts/cds-feedback-generator/PRD.md)).

---

## What NOT to do (in this repo)

- Do not implement auth, encryption, or ACL layers — the enterprise git host provides those (NFR-S1).
- Do not create alternative storage (DBs, caches, indexes). The vault is canonical state; git history is the audit trail (NFR-R2).
- Do not use `git add .` or `git add -A` from skill logic. Always scope commits to the file being modified (FR9, settings.json `permissions.deny`).
- Do not use file mtime or frontmatter timestamps to detect post-polish edits. Use `git diff` against the last `polish:`-prefixed commit plus `git status --porcelain` ([SPEC-GIT-01](./polished-note-spec.md#spec-git-01--post-polish-manual-edits)).
- Do not add LLM-as-judge logic to `/check-notes`. The validator is rule-based by design (NFR-D2, NFR-M3).
- Do not normalize fields the user did not authorize. `/polish` reads `config/bilingual-fields.json` and respects per-field policy.
- Do not write outside the guard-scoped path for the active skill. If a skill needs to touch another file, it is out of scope; raise the question in PR review first.

---

## Manual fallback procedures (assistive, not gate-keeping — NFR-R1)

If any skill is unavailable (Anthropic outage, broken dependency, repo desync), the system is assistive — the CDS cycle can still complete:

- `/polish` fallback: hand-restructure the note against [SPEC-BEHAVIOR-01](./polished-note-spec.md#spec-behavior-01--observation-rubric-behavior--context--impact) using the worked example in [`feedback-guidelines.md`](./feedback-guidelines.md). Commit manually with `polish: <basename>` to preserve the audit trail.
- `/check-notes` fallback: open `polished-note-spec.md`, walk each Rule-ID against your recent notes manually. Time-boxed: 5 minutes per quarter is enough for a sanity sweep.
- `/feedback` fallback: write the feedback by hand following the structure in [`.claude/skills/SKILL.md`](./.claude/skills/SKILL.md) (the synthesis core). The references library lives at `.claude/skills/references/`.

These fallbacks are documented at greater length in [`README.md`](./README.md).
