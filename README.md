# cds-feedback-generator

A Claude Code-orchestrated Obsidian vault that turns daily team observations into evidence-cited Endava CDS feedback drafts. Four managers share the vault. Three skills (`/polish`, `/check-notes`, `/feedback`) run at three cadences (daily-ish, weekly, quarterly).

If you have already cloned the repo and want to know what to read first, jump to [Master Index](#master-index). If you are new, start with [Bootstrap](#bootstrap).

---

## Bootstrap

Copy-paste the steps below in order. Total time: ~15 minutes including `uv sync`.

```bash
# 1. Clone the team repo (URL provided by the team lead).
git clone <repo-url> endava-feedback
cd endava-feedback

# 2. Install UV if not present.
#    macOS / Linux:
curl -LsSf https://astral.sh/uv/install.sh | sh
#    or with Homebrew:
brew install uv

# 3. Sync the Python environment.
uv sync

# 4. Install the validate-spec pre-commit hook (optional locally, mandatory in CI).
cp scripts/pre-commit .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit

# 5. Verify the validator passes.
./scripts/validate-spec.sh

# 6. Confirm Claude Code is installed and reads the team baseline settings.
#    Open the repo root in Claude Code; .claude/settings.json is the floor;
#    personal overrides go in .claude/settings.local.json (gitignored).

# 7. Pick your manager-id (lowercase, hyphenated ASCII slug — e.g. sofia-gomez)
#    and add yourself to people/ using the people-note template:
cp templates/people-note.template.md people/<your-manager-id>.md
#    Then edit the frontmatter (name, grade, role, squad, line-manager).

# 8. Write your first observation in notes/ using the daily-note template:
cp templates/daily-note.template.md notes/$(date +%Y-%m-%d)-daily.md
#    Edit the file, set author: <your-manager-id>, write one observation
#    backlinking a teammate via [[person-slug]].

# 9. Polish it. /polish runs in Claude Code chat:
#    /polish notes/<today>-daily.md
#    Review the diff. Confirm. The skill auto-commits with `polish: <filename>`.
```

After step 9 you have a polished daily note in git history with the `polish:` prefix and the rubric in [SPEC-BEHAVIOR-01](./polished-note-spec.md#spec-behavior-01--observation-rubric-behavior--context--impact). You're done with bootstrap.

If anything in step 1–9 fails, the manual fallback procedures are in [Manual fallbacks](#manual-fallbacks-skills-down-or-degraded). The system is assistive — the CDS cycle can complete without it.

---

## Master Index

Single-owner-for-v1: Edward.montoya. Post-PoC ownership transfers to Jairo Valderrama. The "last reviewed" column is updated on every PR that materially changes a doc.

| Document | Purpose | Last reviewed |
|---|---|---|
| [`README.md`](./README.md) | Bootstrap + index + changelog (this file) | 2026-04-30 |
| [`CLAUDE.md`](./CLAUDE.md) | AI-facing guard rails read by Claude Code on every invocation | 2026-04-30 |
| [`polished-note-spec.md`](./polished-note-spec.md) | Normative rule set with `Rule-ID`s; drives both `/polish` and `/check-notes` | 2026-04-30 |
| [`feedback-guidelines.md`](./feedback-guidelines.md) | Manager-onboarding companion to the spec; worked examples | 2026-04-30 |
| [`config/bilingual-fields.json`](./config/bilingual-fields.json) | Per-field bilingual policy (`english_only`/`mixed_allowed`) | 2026-04-30 |
| [`templates/daily-note.template.md`](./templates/daily-note.template.md) | New daily-note template (frontmatter + sections) | 2026-04-30 |
| [`templates/people-note.template.md`](./templates/people-note.template.md) | New people-note template (profile + `cds-feedback`) | 2026-04-30 |
| [`templates/README.md`](./templates/README.md) | Template usage and naming conventions | 2026-04-30 |
| [`pyproject.toml`](./pyproject.toml) | UV-managed Python deps (stdlib + pyyaml) | 2026-04-30 |
| [`.claude/settings.json`](./.claude/settings.json) | Team baseline Claude Code settings (Sonnet default; deny `git add .`) | 2026-04-30 |
| [`.gitignore`](./.gitignore) | Excludes `notes/_pending-validation-*.md` and `.claude/settings.local.json` | 2026-04-30 |
| [`scripts/validate-spec.sh`](./scripts/validate-spec.sh) | Validator for `polished-note-spec.md` (FR30); wraps `validate_spec.py` | 2026-04-30 |
| [`scripts/validate_spec.py`](./scripts/validate_spec.py) | Schema check for every fenced YAML rule block | 2026-04-30 |
| [`scripts/pre-commit`](./scripts/pre-commit) | Local pre-commit hook running `validate-spec.sh` | 2026-04-30 |
| [`scripts/filter-by-range.sh`](./scripts/filter-by-range.sh) | Helper: notes whose `date` is in `[start, end]` (FR40) | 2026-04-30 |
| [`scripts/resolve-backlinks.sh`](./scripts/resolve-backlinks.sh) | Helper: `[[person]]` → `people/<person>.md` (FR41) | 2026-04-30 |
| [`scripts/lookup-references.sh`](./scripts/lookup-references.sh) | Helper: `(grade, discipline)` → references content (FR42) | 2026-04-30 |
| [`.claude/skills/polish/SKILL.md`](./.claude/skills/polish/SKILL.md) | `/polish` skill instructions | 2026-04-30 |
| [`.claude/skills/check-notes/SKILL.md`](./.claude/skills/check-notes/SKILL.md) | `/check-notes` skill instructions | 2026-04-30 |
| [`.claude/skills/feedback/SKILL.md`](./.claude/skills/feedback/SKILL.md) | `/feedback` orchestrator (arg parsing, preflight, retrieval, write) | 2026-04-30 |
| [`.claude/skills/SKILL.md`](./.claude/skills/SKILL.md) | Absorbed `cds-feedback` synthesis core delegated to by `/feedback` (FR26, AR21) | 2026-04-30 |
---

## Vault layout

```
endava-feedback/
├── people/                # one file per teammate (shared, no manager-id)
├── notes/                 # FLAT — all managers' notes; frontmatter author scopes
│   └── _pending-validation-<manager-id>.md   # gitignored, per manager
├── templates/             # daily-note + people-note templates
├── config/
│   └── bilingual-fields.json
├── scripts/               # validate-spec, helpers, pre-commit
├── .claude/
│   ├── skills/
│   │   ├── polish/         # /polish slash command
│   │   ├── check-notes/    # /check-notes slash command
│   │   ├── feedback/       # /feedback orchestrator (arg parsing, retrieval, write)
│   │   └── SKILL.md        # absorbed cds-feedback synthesis core (FR26, AR21)
│   ├── settings.json       # team baseline (committed)
│   └── settings.local.json # personal overrides (gitignored)
├── polished-note-spec.md  # NORMATIVE
├── feedback-guidelines.md # ADVISORY
├── CLAUDE.md
├── README.md
├── pyproject.toml
└── .gitignore
```

---

## Skills cheat-sheet

| Skill | Cadence | Invocation | Output |
|---|---|---|---|
| `/polish` | session-end-ish | `/polish notes/<file>.md` | Diff in chat → confirm → in-place rewrite + `polish:` commit |
| `/check-notes` | weekly or on-demand | `/check-notes` (optional `--since YYYY-MM-DD`) | `notes/_pending-validation-<your-id>.md` checklist (gitignored) |
| `/feedback` | quarterly | `/feedback person=<id> range=<start>..<end> mode=<light\|promotion>` | Draft appended to `people/<id>.md` under `## cds-feedback / ### <cycle>` |

All three skills enforce the [frontmatter-author runtime guard](./CLAUDE.md#runtime-guard-rails--assert-before-write). Mismatch exits non-zero with a human-readable error.

---

## Manual fallbacks (skills down or degraded)

The system is **assistive, not gate-keeping**. If any skill is unavailable, the CDS cycle still completes. Each procedure below has been executed at least once.

### `/polish` is unavailable

1. Open the raw daily note.
2. For each observation, restructure under the rubric in [SPEC-BEHAVIOR-01](./polished-note-spec.md#spec-behavior-01--observation-rubric-behavior--context--impact). The worked example in [`feedback-guidelines.md`](./feedback-guidelines.md#a-worked-example) is the reference.
3. Translate any Spanish fragments per [SPEC-BILINGUAL-01](./polished-note-spec.md#spec-bilingual-01--bilingual-fields-and-target-language) and `config/bilingual-fields.json`.
4. Add `[[person-slug]]` backlinks for every named teammate ([SPEC-BACKLINK-01](./polished-note-spec.md#spec-backlink-01--person-backlinks-resolve-to-people)).
5. Manually commit: `git add notes/<file>.md && git commit -m "polish: <file>.md"`. The `polish:` prefix is what `/check-notes` keys on for post-polish-edit detection.

### `/check-notes` is unavailable

1. Open `polished-note-spec.md`. Each `## SPEC-…-NN` heading is a rule.
2. Walk your recent notes (`ls -1 notes/*.md | head -20`) against each rule. Frontmatter present? Rubric fields present per observation? Backlinks resolve to existing people-notes? No `seems`/`appears` in `behavior`?
3. Note any violations on paper or in a personal scratch file. Re-run `/polish` (or hand-fix per the fallback above) on each.
4. Time-box: 5 minutes per cycle is enough for a sanity sweep across a quarter of notes.

### `/feedback` is unavailable

1. Use [`scripts/filter-by-range.sh`](./scripts/filter-by-range.sh) to pull the in-range notes for your manager-id and the cycle range.
2. For each direct report, manually walk the resulting note set and pull observations that backlink them.
3. Open the synthesis core at [`.claude/skills/SKILL.md`](./.claude/skills/SKILL.md) (the absorbed `cds-feedback` skill that `/feedback` normally delegates to) and use it as a structural template — discipline-only references live at `.claude/skills/references/`.
4. Write the draft by hand into `people/<id>.md` under `## cds-feedback / ### <cycle-id>`. Cite source notes by `[[YYYY-MM-DD]]` filename so the audit trail is preserved.

---

## Changelog

Records **functional modifications only** — skill behavior, spec rule changes, architecture decisions. 

| Date | Change | Author |
|---|---|---|
| 2026-04-30 | Initial v1 build: Epic 1 vault foundation (templates, spec, validator, settings, gitignore, UV env, CLAUDE.md, README), Epic 2 `/polish` skill, Epic 3 `/check-notes` skill, Epic 4 `/feedback` skill, Epic 5 retrospective template. | foundation-dev + skills-dev |

---

## License & ownership

Internal Endava tooling. Repo lives on the team's enterprise-managed git host (NFR-S1). Every change ships via PR (NFR-S4) — no out-of-band channels.
