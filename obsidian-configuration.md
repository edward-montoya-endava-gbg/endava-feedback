# Obsidian Configuration

This document defines the exact Obsidian settings for this vault so notes can be created with templates automatically.

## Scope

- Daily notes in `notes/` should be created automatically from `templates/daily-note.template.md`.
- People notes in `people/` should be created automatically from `templates/people-note.template.md`.

## 1) Enable required plugins

1. Open `Settings -> Core plugins`.
2. Enable:
   - `Templates`
   - `Daily notes`
3. Open `Settings -> Community plugins`.
4. If needed, disable restricted mode.
5. Install and enable `Templater` (author: `SilentVoid13`).

## 2) Core Templates setting

Open `Settings -> Templates`:

- `Template folder location`: `templates`

## 3) Daily note automatic creation

Open `Settings -> Daily notes`:

- `New file location`: `notes`
- `Date format`: `YYYY-MM-DD-[daily]`
- `Template file location`: `templates/daily-note.template.md`

Usage:

1. Run command: `Open today's daily note`.
2. Obsidian will create/open `notes/YYYY-MM-DD-daily.md` with the template content.

## 4) People note automatic template on new file

Open `Settings -> Templater`:

- `Template folder location`: `templates`
- `Trigger Templater on new file creation`: `ON`

Under `Folder Templates`, add this rule:

- Folder: `people`
- Template: `templates/people-note.template.md`

Usage:

1. Create a new note inside `people/` (example: `people/ana-lopez.md`).
2. The people template is applied automatically.

## 5) Optional rule for manual notes in `notes/`

If you also create non-daily notes manually in the `notes/` folder and want the same base structure:

- Add Templater folder rule:
  - Folder: `notes`
  - Template: `templates/daily-note.template.md`

## 6) If Templater is unavailable

Without Templater, only daily-note automation is native (via `Daily notes`).

People-note fallback:

1. Create `people/<person-slug>.md`.
2. Insert template manually with command `Templates: Insert template`.
3. Select `people-note.template.md`.
