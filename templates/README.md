# Vault Templates

Two Obsidian templates ship with the vault. Both are copy-and-fill — Obsidian's "Templates" core plugin can wire them in (Settings → Core plugins → Templates → Template folder location: `templates/`).

## Files

- [`daily-note.template.md`](./daily-note.template.md) — new daily note. Pre-fills `date` (today, ISO 8601) and a placeholder `author`. After copy, replace `<your-manager-id>` with your slug. The Description and Feedback sections match the structure `/polish` and `/check-notes` expect.
- [`people-note.template.md`](./people-note.template.md) — new people-note. Pre-fills the five required frontmatter fields (`name`, `grade`, `role`, `squad`, `line-manager`) and an empty `## cds-feedback` section that `/feedback` writes into.

## Conventions

- **File naming.** Daily notes: `notes/YYYY-MM-DD-<slug>.md` (e.g., `notes/2026-04-30-daily.md`). People notes: `people/<person-slug>.md`.
- **Person slug.** Lowercase, hyphenated, ASCII. `people/diego-rivera.md`, not `people/Diego Rivera.md`. The slug is the basename used in `[[person-slug]]` backlinks (see [SPEC-BACKLINK-01](../polished-note-spec.md#spec-backlink-01--person-backlinks-resolve-to-people)).
- **Backlinks.** Daily-note observations link to people via `[[person-slug]]`. Obsidian renders the backlink and shows the daily note in the people-note's Backlinks panel (FR3).
- **Frontmatter.** Both templates use the YAML schema enforced by [SPEC-FRONTMATTER-01](../polished-note-spec.md#spec-frontmatter-01--daily-note-frontmatter-shape) and [SPEC-PEOPLE-01](../polished-note-spec.md#spec-people-01--people-note-purity).

See [`feedback-guidelines.md`](../feedback-guidelines.md) for a worked example of a raw note becoming a polished note.
