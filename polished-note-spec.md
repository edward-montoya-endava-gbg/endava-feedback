# Polished Note Spec

**Status:** normative
**Owner:** edward.montoya (v1) → jairo-valderrama (v1.1+)
**Last reviewed:** 2026-04-30

This spec is the **single source of truth** for what a "polished" daily note must look like in the cds-feedback-generator vault. It drives both `/polish` (which restructures notes against this spec) and `/check-notes` (which validates notes against this spec).

The file is **hybrid markdown + YAML**:

- **Prose** explains the rule for human readers and is loaded as prompt context by `/polish`.
- **Fenced YAML blocks** (```yaml) keyed by `rule_id` are extracted by `scripts/validate-spec.sh` and by `/check-notes` for deterministic rule application.

Every fenced YAML block in this file MUST conform to the schema in [§Rule schema](#rule-schema). See [validate-spec.sh](./scripts/validate-spec.sh) for the validator.

Cross-doc convention: rules are referenced from elsewhere (skills, [feedback-guidelines.md](./feedback-guidelines.md)) by their `rule_id` (e.g., `SPEC-BEHAVIOR-01`) — never by line number, never by paraphrase.

---

## Rule schema

Every rule's YAML block MUST have these fields:

- `rule_id` — string, unique within this file. Format: `SPEC-<TOPIC>-<NN>` (uppercase topic, two-digit number).
- `type` — one of `structure`, `phrasing`, `backlink`, `bilingual`, `frontmatter`, `git`, `meta`.
- `applies_to` — one of `daily-note`, `people-note`, `observation`, `frontmatter`, `body`.
- `severity` — one of `error`, `warning`. `error` blocks polish output / fails check-notes; `warning` is advisory.
- `summary` — one-line human-readable rule description.
- `check` — object describing the deterministic check `/check-notes` runs:
  - `kind` — one of `regex`, `field_present`, `field_pattern`, `git`, `wikilink`, `composite`.
  - `target` — what is checked (path, field name, section name).
  - `pattern` (when `kind: regex` or `kind: field_pattern`) — Python re-compatible regex.
  - `must_match` (when `kind: regex`) — true if pattern must match, false if it must NOT match.
  - `fields` (when `kind: composite` or `kind: field_present`) — list of field names.
- `fix_hint` — plain-English one-line fix suggestion (used by `/check-notes` checklist).

```yaml
rule_id: SPEC-META-01
type: meta
applies_to: frontmatter
severity: error
summary: Every daily note must have an `author` and `date` frontmatter field.
check:
  kind: composite
  target: frontmatter
  fields:
    - author
    - date
fix_hint: "Add `author: <your-manager-id>` and `date: YYYY-MM-DD` to the YAML frontmatter at the top of the note."
```

---

## SPEC-FRONTMATTER-01 — Daily-note frontmatter shape

A daily note's YAML frontmatter MUST include:

- `date` — ISO 8601 (`YYYY-MM-DD`).
- `author` — the manager-id slug (lowercase, hyphenated, ASCII).

A daily note's frontmatter MAY include `title`, `tags`, `polished` (set by `/polish` as a marker timestamp).

```yaml
rule_id: SPEC-FRONTMATTER-01
type: frontmatter
applies_to: daily-note
severity: error
summary: Daily note frontmatter must declare `date` (ISO 8601) and `author` (manager-id slug).
check:
  kind: composite
  target: frontmatter
  fields:
    - date
    - author
fix_hint: "Add `date: YYYY-MM-DD` and `author: <your-manager-id>` to the YAML frontmatter."
```

```yaml
rule_id: SPEC-FRONTMATTER-02
type: frontmatter
applies_to: daily-note
severity: error
summary: Daily note `date` must be ISO 8601 (YYYY-MM-DD).
check:
  kind: field_pattern
  target: frontmatter.date
  pattern: ^\d{4}-\d{2}-\d{2}$
fix_hint: Rewrite the `date:` value as YYYY-MM-DD (e.g., 2026-04-30).
```

```yaml
rule_id: SPEC-FRONTMATTER-03
type: frontmatter
applies_to: daily-note
severity: error
summary: Daily note `author` must be a lowercase-hyphenated ASCII slug matching the manager-id convention.
check:
  kind: field_pattern
  target: frontmatter.author
  pattern: ^[a-z0-9][a-z0-9-]*$
fix_hint: Rewrite the `author:` value as a lowercase, hyphenated ASCII slug (e.g., `sofia-gomez`).
```

---

## SPEC-BEHAVIOR-01 — Observation rubric (behavior + context + impact)

Every feedback observation in a polished daily note MUST be structured as three explicit fields:

- **behavior** — what the person did (concrete, third-person, observable verb).
- **context** — when / where / which situation (anchors the observation in the working week).
- **impact** — the effect, implication, or "so what" (named outcome, downstream consequence, or surfaced opportunity).

The three fields MUST appear together; an observation that has only `behavior` (or only `behavior` + `context`) is incomplete and triggers a check-notes failure.

The fields MAY be rendered as a markdown sub-list under each observation, or as a YAML-style sub-block, as long as `behavior:`, `context:`, and `impact:` are textually present in the observation.

Example (canonical form):

```markdown
- [[diego-rivera]] — Architecture spike on auth refactor
  - behavior: Proactively framed three implementation alternatives and walked the team through tradeoffs.
  - context: Sprint review on 2026-04-28; auth-refactor spike was an open question for the squad.
  - impact: Team converged on option B in 20 minutes instead of the previous week's stalled discussion; Diego now owns the migration plan.
```

```yaml
rule_id: SPEC-BEHAVIOR-01
type: structure
applies_to: observation
severity: error
summary: Every observation must have explicit `behavior`, `context`, and `impact` fields.
check:
  kind: composite
  target: observation
  fields:
    - behavior
    - context
    - impact
fix_hint: Restructure the observation under the three-field rubric — behavior (what), context (when/where), impact (so-what). Run `/polish` to do this automatically.
```

---

## SPEC-PHRASING-01 — Behavior, not interpretation

The `behavior` field MUST describe an observable action, not an inferred mental state or trait. Phrases like "seems anxious", "appears to", "looks unmotivated", "feels disengaged", "seemed to struggle" are interpretation, not evidence — they belong (if at all) in the `impact` field as a hypothesis tied to a downstream consequence.

Forbidden interpretive verbs in `behavior`:

- `seems`, `seemed`
- `appears`, `appeared`
- `looks`, `looked`
- `feels`, `felt`
- `comes across as`

```yaml
rule_id: SPEC-PHRASING-01
type: phrasing
applies_to: observation
severity: error
summary: The behavior field must describe an observable action, not an interpreted mental state.
check:
  kind: regex
  target: observation.behavior
  pattern: \b(seems?|seemed|appears?|appeared|looks?|looked|feels?|felt|comes? across as)\b
  must_match: false
fix_hint: Rewrite the behavior to describe what the person did or said, not what you inferred about their state. Move any inference to the impact field, tied to a concrete outcome.
```

---

## SPEC-PHRASING-02 — Source-relative phrasing

Daily notes written in second person ("you said", "your team", "during your leave") are acceptable in raw form because the manager is writing for themselves. Polished notes MUST use neutral third-person phrasing because they will be retrieved by `/feedback` for synthesis into platform-facing language.

```yaml
rule_id: SPEC-PHRASING-02
type: phrasing
applies_to: observation
severity: warning
summary: Polished observations should use neutral third-person phrasing, not second person.
check:
  kind: regex
  target: observation
  pattern: \b(you|your|you're|you've|you'll)\b
  must_match: false
fix_hint: Rewrite second-person phrasing as neutral third-person. "your team" → "the team"; "during your leave" → "during a period of leadership coverage". `/polish` does this automatically.
```

---

## SPEC-BACKLINK-01 — Person backlinks resolve to people/

Every observation that names a team member MUST link to that team member with an Obsidian-style `[[person-slug]]` backlink, where `person-slug` is the basename of an existing `people/<person-slug>.md` file.

**v1 detection scope:** `/check-notes` flags `[[person]]` backlinks that do not resolve to an existing `people/<person>.md`. Named-in-prose detection (an observation that mentions a person by name without any `[[ ]]` backlink) is **NOT** detected in v1 — the rule-based validator has no way to recognize "Diego" as a person without either named-entity recognition or a curated team-roster config artifact, and the spec's "no LLM-as-judge" commitment (NFR-D2) rules out the former. Authoring discipline is the v1 mitigation: managers add backlinks when polishing.

> **TODO (v1.1):** Ship a `config/team-roster.json` file enumerating known person slugs + display-name aliases, then extend the validator to scan observation prose against the roster and flag mentions missing a backlink. Until then, the rule prose for `/check-notes` describes only the resolvable-backlink check; the named-in-prose case is a v1.1 acceptance criterion.

```yaml
rule_id: SPEC-BACKLINK-01
type: backlink
applies_to: observation
severity: error
summary: Each [[person-slug]] backlink in an observation must resolve to an existing people-note. (v1 scope; named-in-prose detection deferred to v1.1.)
check:
  kind: wikilink
  target: observation
  pattern: \[\[([a-z0-9][a-z0-9-]*)\]\]
fix_hint: Add `[[person-slug]]` near the person's name and confirm `people/<slug>.md` exists. The slug is the basename of the people-note. Create the people-note first if it doesn't exist.
```

---

## SPEC-BILINGUAL-01 — Bilingual fields and target language

The polisher and validator share a single source of truth for which note fields accept bilingual input: [`config/bilingual-fields.json`](./config/bilingual-fields.json).

- Fields declared `english_only` MUST be in English in polished output. The validator flags Spanish-language fragments.
- Fields declared `mixed_allowed` MAY contain Spanish during raw capture; `/polish` normalizes them to `target_language` (English in v1).
- The bilingual-fields JSON declares the regex patterns used to detect Spanish-language fragments (`spanish_fragment_patterns`).

Reference for translation policy: [`bilingual-input-reference.md`](./.claude/skills/references/bilingual-input-reference.md) — preserve meaning, do not embellish, ask before silently disambiguating.

```yaml
rule_id: SPEC-BILINGUAL-01
type: bilingual
applies_to: body
severity: error
summary: Fields declared `english_only` in config/bilingual-fields.json must contain no Spanish-language fragments after polish.
check:
  kind: composite
  target: config/bilingual-fields.json
  fields:
    - target_language
    - fields
    - spanish_fragment_patterns
fix_hint: Run `/polish` to normalize bilingual phrasing. If the field is `english_only` and a Spanish fragment remains, rewrite the fragment in English following bilingual-input-reference.md.
```

---

## SPEC-EMPTY-01 — Empty notes

A daily note that has no body content beyond frontmatter, or a feedback section with no observations, is empty by definition. `/check-notes` flags empty notes so the manager can decide to either fill them or delete them.

```yaml
rule_id: SPEC-EMPTY-01
type: structure
applies_to: daily-note
severity: warning
summary: Daily notes must contain at least one observation in the feedback section.
check:
  kind: regex
  target: body.feedback
  pattern: \S
  must_match: true
fix_hint: Either add at least one observation under the Feedback section, or delete the empty note.
```

---

## SPEC-PEOPLE-01 — People-note purity

`people/<person>.md` MUST NOT carry an `author` field (that field is reserved for daily notes per [SPEC-FRONTMATTER-01](#spec-frontmatter-01--daily-note-frontmatter-shape)). The file does not get re-attributed when a direct report transfers between managers, so transfers are no-ops at the people-note level. The "who observed this person on a given day" relationship is a property of each daily note's `author`, not of the people-note.

`people/<person>.md` frontmatter:

- `name` — display name (mixed-language allowed).
- `grade` — Endava grade code (JT, TL, ST, EN, SE, CL, SC). Order matches the canonical hierarchy in [`grade-hierarchy-reference.md`](./.claude/skills/references/grade-hierarchy-reference.md).
- `role` — Endava role string.
- `squad` — squad name.
- `line-manager` — current line-manager-id slug. **Load-bearing for `/feedback` write-scope:** `/feedback` asserts `line-manager == current-manager-id` before writing into the target's `## cds-feedback / ### <cycle-id>` section. People-notes have no `author` field per AR8, so `line-manager` is the content-level scoping field for the write guard. Not load-bearing for read scope (`/feedback` retrieves `notes/*.md` by `author`), for cross-manager readability (all four managers can read all `people/*.md`), or for historical attribution (prior-cycle citations carry their own author trail via the cited daily note). Updated when the manager-of-record changes; an out-of-date `line-manager` causes `/feedback` to refuse-with-error rather than silent misattribution (NFR-R5).

```yaml
rule_id: SPEC-PEOPLE-01
type: frontmatter
applies_to: people-note
severity: error
summary: People-notes must declare name, grade, role, squad, line-manager in frontmatter and contain a `## cds-feedback` section.
check:
  kind: composite
  target: frontmatter
  fields:
    - name
    - grade
    - role
    - squad
    - line-manager
fix_hint: Add the five required frontmatter fields. Use the people-note template at `templates/people-note.template.md`.
```

---

## SPEC-GIT-01 — Post-polish manual edits

`/polish` records its work via a git commit with the prefix `polish:` scoped to a single file path. Any manual edit to a note after its last `polish:` commit indicates the note has drifted from polished form.

`/check-notes` detects post-polish drift via two mechanisms:

- `git diff <last-polish-commit>..HEAD -- <note>` for tracked changes.
- `git status --porcelain` for new (untracked) notes never committed and for edits saved but not staged.

Detection MUST NOT rely on file mtime or frontmatter timestamps — both are unreliable per the Implementation Profile.

```yaml
rule_id: SPEC-GIT-01
type: git
applies_to: daily-note
severity: warning
summary: A note manually edited after its last `polish:` commit should be re-polished.
check:
  kind: git
  target: working-tree
fix_hint: Run `/polish <note-path>` to re-normalize the note. If the manual edit was intentional and minimal, re-running polish will produce a near-empty diff.
```

---

## SPEC-COMMIT-01 — Polish commit format

The `/polish` skill MUST stage exactly the polished note (`git add <path>`) and commit with the message format `polish: <basename>`. It MUST NOT use `git add .` or `git add -A`.

```yaml
rule_id: SPEC-COMMIT-01
type: git
applies_to: daily-note
severity: error
summary: "Polish auto-commit must use scoped `git add <file>` and `polish: <basename>` message."
check:
  kind: regex
  target: git-log
  pattern: "^polish: [^\\s]+\\.md$"
  must_match: true
fix_hint: Re-run `/polish` — the skill enforces this format. Do not hand-edit polish commit messages.
```

---

## Cross-references

- [`feedback-guidelines.md`](./feedback-guidelines.md) — advisory companion that cites rule IDs from this file with concrete examples.
- [`config/bilingual-fields.json`](./config/bilingual-fields.json) — programmatic config for SPEC-BILINGUAL-01.
- [`scripts/validate-spec.sh`](./scripts/validate-spec.sh) — extracts and validates every YAML block in this file.
- [`CLAUDE.md`](./CLAUDE.md) — runtime guard rails referenced by all three skills.
