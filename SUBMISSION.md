# Submission Checklist

## Deliverables Checklist

- [x] Source code in repository (excluding secrets such as `docs/.env`, `db.sqlite3`, and `.venv/`)
- [x] `README.md` — setup, local run, `.txt`/`.md` 1 MB import details, test command, sharing & Render instructions
- [x] `ARCHITECTURE.md` — prioritized slice, optimistic concurrency, `nh3` sanitization, sharing, and tradeoffs
- [x] `AI_WORKFLOW.md` — AI tools used, modifications/rejections, and verification steps
- [x] `SUBMISSION.md` — deliverable checklist, current scope, and 2–4 hour roadmap
- [ ] Live Render URL: _Pending Render dashboard deployment (see deployment instructions)_
- [ ] Walkthrough video URL (`video.txt`): _Pending recording/upload to Google Drive_
- **Demo accounts**: `alice`, `bob`, `carol` (password: `demo12345` after running `python manage.py seed`)

## Working vs. Incomplete / Scoped Out

### Working
- User signup, login, and logout (`UserCreationForm`, Django session auth)
- Create, rename, filter, edit (rich text toolbar + word count), and delete owned documents
- Manual save & `Ctrl/Cmd + S` save with optimistic `version` locking (`409` on conflict) and `nh3` HTML sanitization
- UTF-8 `.txt` and `.md` file imports up to 1 MB (`1,000,000` bytes)
- Share edit access with other existing users by username (owner-only share/delete)
- Toggle Public/Private link via GitHub Gist API (`GITHUB_TOKEN` + `certifi` SSL) and `/s/<uuid:token>/` public view route
- Inline AI writing/editing assistant (`POST /ai/` with `gemini-3.5-flash-lite`)
- Automated Django test suite (`9` passing tests in `docs/tests.py`)

### Incomplete / Scoped Out
- Real-time collaborative editing / live presence cursors
- Debounced autosave and document revision history
- Revoking shared user access and view-only collaborator roles
- `.docx` or PDF import/export
- Managed PostgreSQL database for persistent multi-deploy storage on Render (currently SQLite)
- Live Render URL and walkthrough video link (`video.txt`)

## What to Build Next (2–4 Hours)

1. **Managed PostgreSQL on Render**: Configure `dj-database-url` + `psycopg` so documents and accounts persist across Render redeploys and container restarts.
2. **Granular Sharing Controls**: Add a collaborator join table with `viewer` vs. `editor` permissions and a button to revoke access.
3. **Autosave & Version History**: Add debounced background saves with conflict resolution prompts and stored snapshots for rollback.
4. **Modern Rich-Text Editor**: Replace `document.execCommand` with TipTap or ProseMirror for predictable cross-browser formatting and Markdown shortcuts.
