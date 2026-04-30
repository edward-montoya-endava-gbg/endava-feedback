# Feedback Guidelines

**Status:** advisory (not normative — see [polished-note-spec.md](./polished-note-spec.md) for the contract)
**Owner:** edward.montoya (v1) → jairo-valderrama (v1.1+)
**Last reviewed:** 2026-04-30

This document is the **manager-onboarding companion** to [polished-note-spec.md](./polished-note-spec.md). Where the spec is the contract that `/polish` and `/check-notes` enforce mechanically, this guide explains *why* the rules look the way they do and what good notes feel like in practice. Read this once when you join the team; refer back when a `/check-notes` failure is opaque.

Every rule reference uses the scoped-pointer convention — link plus rule-ID. If a rule disappears from the spec, the broken pointers here become visible at next review.

---

## What good notes look like — at a glance

A polished daily note has three structural commitments:

1. **One observation per moment that matters.** Not one per sprint, not one per stand-up — one per behaviour worth remembering in three months.
2. **Three fields per observation: behavior, context, impact.** This is the rubric in [SPEC-BEHAVIOR-01](./polished-note-spec.md#spec-behavior-01--observation-rubric-behavior--context--impact).
3. **A `[[person-slug]]` backlink for every person named.** This is the contract in [SPEC-BACKLINK-01](./polished-note-spec.md#spec-backlink-01--person-backlinks-resolve-to-people).

Everything else (frontmatter shape, file naming, language normalization) is mechanical and gets handled by `/polish` if you let it.

---

## A worked example

### Raw input — what you'd write in flow

You finish a sprint review and jot two observations into today's daily note:

```markdown
---
date: 2026-04-30
author: sofia-gomez
---

## Description
Sprint review for the auth-refactor squad. Diego led the spike discussion, Andrea presented her first stand-up update.

## Feedback
- Diego participó en la architecture review and led the discussion about three options. Realmente lo hizo bien — antes de esto seemed quiet en estas reuniones.
- Andrea presentó por primera vez en stand-up. Le costó arrancar pero terminó explicando el bug bien.
```

Notes about the raw form:

- It mixes Spanish and English — fine, that's how managers actually write at speed.
- It has interpretation in the first observation (`seemed quiet`) — fine for raw, has to leave for polished.
- It's missing `[[person]]` backlinks — fine for raw, has to be added in polished.
- It has no behavior + context + impact rubric — fine for raw, that's the polish job.

### After `/polish`

```markdown
---
date: 2026-04-30
author: sofia-gomez
polished: 2026-04-30T17:42:00Z
---

## Description
Sprint review for the auth-refactor squad. Diego led the spike discussion; Andrea presented her first stand-up update.

## Feedback
- [[diego-rivera]] — Architecture spike on auth refactor
  - behavior: Framed three implementation alternatives during the architecture review and walked the team through the tradeoffs.
  - context: Sprint review on 2026-04-30; the auth-refactor spike was an open question for the squad.
  - impact: The team converged on option B in 20 minutes; Diego now owns the migration plan. Marked shift from prior reviews where he contributed less.
- [[andrea-flores]] — First stand-up presentation
  - behavior: Presented a bug-investigation update during stand-up; opened with the symptom and walked through the investigation steps.
  - context: Daily stand-up on 2026-04-30; first presenting role for Andrea.
  - impact: Squad understood the bug in one pass; no follow-up questions needed.
```

What changed:

- **[SPEC-BEHAVIOR-01](./polished-note-spec.md#spec-behavior-01--observation-rubric-behavior--context--impact)** — each observation now has explicit `behavior`, `context`, `impact`.
- **[SPEC-PHRASING-01](./polished-note-spec.md#spec-phrasing-01--behavior-not-interpretation)** — `seemed quiet` left the observation entirely. The contrast (with prior reviews) became part of `impact`, where it is tied to a concrete change rather than a guess about an interior state.
- **[SPEC-BILINGUAL-01](./polished-note-spec.md#spec-bilingual-01--bilingual-fields-and-target-language)** — Spanish phrasing normalized to English. `participó en la architecture review` → `during the architecture review`. Meaning preserved; no embellishment.
- **[SPEC-BACKLINK-01](./polished-note-spec.md#spec-backlink-01--person-backlinks-resolve-to-people)** — `[[diego-rivera]]` and `[[andrea-flores]]` added; both resolve to existing people-notes.

What stayed the same:

- The two observations. `/polish` does not invent observations, drop them, or merge them. It restructures.

---

## Why behavior + context + impact

**Behavior** is the only field that has to be observable. If it is not something you saw or heard, it is not behavior. The rubric is harsh on this point because the alternative is feedback grounded in inference, which is the failure mode that kills cross-manager consistency: two managers watching the same person can write very different "feedback" if they each fold their own interpretation into the observation.

**Context** anchors the observation in time and place. Without it, three months later neither you nor `/feedback` can tell whether a behavior was a one-off or part of a pattern. The convention is to name the meeting / event and date.

**Impact** answers "so what". A behavior without impact is trivia; a behavior with impact is evidence. Impact is also where interpretation legitimately lives — the inference *is* about consequence, not about the person's mental state. "Diego now owns the migration plan" is an inference, but it is checkable against next sprint's planning.

---

## Why the strict person-backlink rule

`/feedback` retrieves observations by walking `[[person-slug]]` backlinks (see [SPEC-BACKLINK-01](./polished-note-spec.md#spec-backlink-01--person-backlinks-resolve-to-people)). An observation that names someone in prose without a backlink is invisible to retrieval — you wrote it, it is in your vault, and `/feedback` will silently omit it three months from now. The strict rule prevents the silent-omission failure mode.

If you find yourself wanting to mention someone whose people-note does not yet exist, create the people-note first (use `templates/people-note.template.md`). It takes 30 seconds.

---

## Bilingual writing — the policy in one paragraph

Write in whatever language the moment lands in. `/polish` will normalize bilingual fields to English (the v1 target language) following [SPEC-BILINGUAL-01](./polished-note-spec.md#spec-bilingual-01--bilingual-fields-and-target-language). Translation rules: preserve meaning, do not embellish. `propone mejoras` becomes `proposes improvements`, not `championed transformative initiatives`. Frontmatter fields like `author` and `grade` are English-only by convention — no normalization needed. See the per-field policy in [`config/bilingual-fields.json`](./config/bilingual-fields.json).

---

## Common `/check-notes` failures and how to think about them

When `/check-notes` flags one of your notes, it gives a Rule-ID and a one-line fix hint. The mapping below explains the underlying intent so you can decide whether the rule fits your situation or whether the rule itself is wrong (in which case raise a PR against the spec).

### "Missing rubric fields" — [SPEC-BEHAVIOR-01](./polished-note-spec.md#spec-behavior-01--observation-rubric-behavior--context--impact)

Almost always means the observation is `behavior` only — you wrote what happened but not when or what came of it. Re-run `/polish` and it will prompt you for the missing fields if it can't infer them from surrounding text.

### "Interpretation phrasing" — [SPEC-PHRASING-01](./polished-note-spec.md#spec-phrasing-01--behavior-not-interpretation)

Triggered by verbs like `seems`, `appears`, `looks`. The fix is rarely to delete the inference — it is to move it to `impact` and tie it to a concrete consequence. "Diego seemed engaged" → "Diego asked three follow-up questions about the migration plan; he is now the squad's go-to for auth questions."

### "Unresolved person backlink" — [SPEC-BACKLINK-01](./polished-note-spec.md#spec-backlink-01--person-backlinks-resolve-to-people)

A `[[person-slug]]` you wrote does not resolve to an existing `people/<slug>.md`. Either the spelling is wrong, or the people-note has not been created yet. The fix hint names the unresolved slug.

**v1 caveat:** `/check-notes` only catches *unresolved* backlinks. It does NOT catch observations that mention someone by name without any backlink at all (e.g., "Diego presented at stand-up" with no `[[diego-rivera]]`). Detecting that case needs a team-roster config artifact and is deferred to v1.1 — see the TODO in [SPEC-BACKLINK-01](./polished-note-spec.md#spec-backlink-01--person-backlinks-resolve-to-people). Until then, authoring discipline at polish time is the only safeguard against the silent-omission failure mode `/feedback` would otherwise hit three months later.

### "Post-polish manual edit" — [SPEC-GIT-01](./polished-note-spec.md#spec-git-01--post-polish-manual-edits)

You polished a note and then edited it in Obsidian without re-polishing. The note is now drifted from spec. Re-running `/polish` is a near-no-op if the manual edit was minor.

### "Partial bilingual normalization" — [SPEC-BILINGUAL-01](./polished-note-spec.md#spec-bilingual-01--bilingual-fields-and-target-language)

`/polish` left a Spanish fragment in an `english_only` field. Usually a translation edge-case. Either rewrite the fragment in English, or expand `config/bilingual-fields.json` to mark the field `mixed_allowed` if the team agrees.

### "Empty note" — [SPEC-EMPTY-01](./polished-note-spec.md#spec-empty-01--empty-notes)

Daily note has frontmatter but no observations. Either fill it or delete it. There is no third option that produces useful evidence three months later.

---

## When the spec is wrong

If a `/check-notes` failure does not point at a real quality issue, the spec is wrong, not you. Open a PR against `polished-note-spec.md` proposing the change. The validator and `/check-notes` will move with the spec — no skill code change is needed for new rules (that is the point of [NFR-M3](./_bmad-output/planning-artifacts/cds-feedback-generator/PRD.md#maintainability)).

---

## Cross-references

- [`polished-note-spec.md`](./polished-note-spec.md) — the contract (Rule-IDs); this guide cites it.
- [`config/bilingual-fields.json`](./config/bilingual-fields.json) — bilingual policy.
- [`.claude/skills/references/bilingual-input-reference.md`](./.claude/skills/references/bilingual-input-reference.md) — translation policy details.
- [`README.md`](./README.md) — bootstrap sequence, master index, manual fallback procedures.
- [`CLAUDE.md`](./CLAUDE.md) — runtime guard rails the skills enforce.
