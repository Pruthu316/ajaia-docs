# Ajaia Docs — Assignment Submission

**Submitted by:** Pruthu Jamadar (`pruthujamadar@gmail.com`)

## Links

- **Drive folder:** https://drive.google.com/drive/folders/1trbM_nVsJsGOmd4eKxvmbjHlprYMkLkV?usp=sharing
- **Live app:** https://ajaia-docs-t8sk.onrender.com/
- **Walkthrough video:** https://drive.google.com/file/d/1YZ-EJmN6sBl2_TLrOHoKGnx8l7cZVPvg/view?usp=sharing
- **GitHub repository:** https://github.com/Pruthu316/ajaia-docs

> **Demo accounts:** `alice`, `bob`, `carol` (password: `demo12345`)

## Deployment & Persistence Notes

- **First load latency:** Hosted on Render's free tier, so the initial cold-start load may take about a minute.
- **Ephemeral SQLite storage:** Application data is stored in SQLite (`db.sqlite3`), which resets whenever the free Render server restarts or redeploys (`build.sh` runs migrations and re-seeds the demo accounts on deploy).
- **Unlisted Gist behavior:** Toggling link sharing creates an unlisted (`"public": False`) GitHub Gist snapshot of the saved document. Gists do not automatically update when a document is later edited and saved, and they are not removed from GitHub if the document is deleted in the app (only clicking **Make Private** deletes the Gist).

## What Works

- **Authentication & Demo Seeding:** User signup (`/signup/`), login (`/login/`), logout (`/logout/`), and seeded demo accounts (`alice`, `bob`, `carol`) via `python manage.py seed`.
- **Document Workspace:** Create blank documents (`/new/`), open documents (`/d/<id>/`), rename titles (1–120 characters), live word count, filter **My documents** and **Shared with me** in the sidebar, and delete owned documents (`/d/<id>/delete/`).
- **Rich-Text Editor & Safe Save:** Formatting toolbar (`B`, `I`, `U`, `H1`, `H2`, `Normal`, `Bullets`, `Numbers`), plain-text paste handling, unsaved-change tracking with `beforeunload` warning, and manual **Save** or `Ctrl/Cmd + S` (`/d/<id>/save/`).
- **Optimistic Concurrency & Sanitization:** Atomic conditional `version` update returning `409 Conflict` if another collaborator saved first, plus server-side HTML sanitization via `nh3.clean` with an explicit tag allowlist (`p`, `br`, `div`, `h1`, `h2`, `h3`, `b`, `strong`, `i`, `em`, `u`, `ul`, `ol`, `li`) and no allowed attributes.
- **File Import (`.txt` / `.md`, max 1 MB):** Upload UTF-8 `.txt` (escaped line-by-line `<p>` tags) or `.md` (rendered via `Markdown` and sanitized via `nh3`) files up to `1,000,000` bytes (`/upload/`).
- **User-to-User Sharing & Access Control:** Owners can grant edit access by username (`/d/<id>/share/`). `get_doc` limits read/save access to `owner` or `shared_with` (returning `404` to unauthorized users); non-owners receive `403` on share and `404` on delete or link toggle.
- **Unlisted GitHub Gist Link Toggle:** Owners can create or delete an unlisted (`"public": False`) `document.md` GitHub Gist via `/d/<id>/toggle-link/` (using `GITHUB_TOKEN` and `certifi` SSL) and copy the resulting Gist URL.
- **Inline AI Writing Assistant:** `POST /ai/` uses `google-genai` (`gemini-3.5-flash-lite`) to draft new text or edit the currently highlighted selection directly in the editor.

## Key Decisions

- **Single Django 5 monolith:** Server-rendered templates and vanilla JavaScript keep auth, CSRF protection, ORM queries, and deployment (`gunicorn` + `whitenoise`) in one simple unit without a separate frontend build step.
- **Optimistic `version` locking over real-time WebSockets:** Prevents silent overwrites with an atomic DB update while keeping the server stateless on WSGI.
- **Strict `nh3` sanitization:** Strips scripts and HTML attributes server-side on both `/save/` and `/upload/` because documents are rendered with `|safe` and shared across users.
- **404 on unauthorized document access:** Hides document existence from unshared users, while enforcing owner-only checks on sharing, deleting, and link toggling.
- **Unlisted GitHub Gists via `urllib` + `certifi`:** Provides shareable external read-only links without adding a heavy GitHub SDK, using explicit CA certs for reliable TLS verification.

## What Is Incomplete

- Real-time collaborative editing and live presence cursors.
- Debounced autosave and document revision history / rollback.
- Granular sharing controls (view-only roles and revoking shared user access).
- Syncing Gist contents on save or deleting the GitHub Gist when a document is deleted.
- Unused `/s/<uuid:token>/` (`public_view`) route and `share_token` / `telegraph_token` model fields (the app uses GitHub Gist URLs instead and never populates `share_token`).
- Persistent PostgreSQL database on Render (currently SQLite on ephemeral disk).
- `.docx` or PDF import/export.

## What I Would Build Next (2–4 Hours)

1. **Managed PostgreSQL on Render:** Add `dj-database-url` and `psycopg` so documents and accounts persist across server restarts and redeploys.
2. **Gist Lifecycle Sync & Cleanup:** Update the Gist (`PATCH /gists/<id>`) when saving a linked document and delete the Gist when a document is deleted (or switch to generating `share_token` for the built-in `/s/<uuid:token>/` view).
3. **Collaborator Management:** Add `viewer` vs. `editor` permission levels and a UI control to revoke shared access.
4. **Autosave & Revision Snapshots:** Add debounced background saves with conflict prompts and stored version snapshots for rollback.
5. **Modern Rich-Text Editor:** Replace `document.execCommand` with TipTap or ProseMirror for consistent cross-browser formatting.

## AI Workflow Summary (from `AI_WORKFLOW.md`)

- **Tools used:** Claude / Gemini (via IDE & Antigravity agent) as a pair-programming assistant for scaffolding, templates/CSS, test expansion, and deployment preparation.
- **Where AI helped:** Rapidly drafting the `Document` model, views, URL routes, and `seed` command; building responsive UI templates (`login.html`, `signup.html`, `editor.html`, `public_doc.html`); and expanding `docs/tests.py` and `build.sh`.
- **Modifications & catches:** Kept `gemini-3.5-flash-lite` in `docs/views.py`; kept a lightweight built-in `docs/.env` loader in `docsite/settings.py` instead of adding `python-dotenv`; implemented `github_gist_call` with `certifi` SSL context to resolve macOS TLS errors; and caught missing `docsite/wsgi.py` and `django.contrib.staticfiles` during local `collectstatic` and `gunicorn --check-config` checks.
- **Verification:** Verified with the automated Django test suite (`.venv/bin/python manage.py test`), local `collectstatic` / `gunicorn --check-config` checks, and manual browser checks of login/signup, editor formatting/saving, and two-user sharing.
