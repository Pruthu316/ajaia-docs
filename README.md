# Ajaia Docs

A lightweight collaborative document editor built with Django 5, SQLite, `nh3` HTML sanitization, Gemini AI writing assistance, and GitHub Gist public link publishing.

## Features

- **Authentication**: Sign up (`/signup/`), sign in (`/login/`), and sign out (`/logout/`), plus seeded demo accounts (`alice`, `bob`, `carol`).
- **Document Workspace**: Create, rename, filter in the sidebar, edit rich text (`B`, `I`, `U`, `H1`, `H2`, `Normal`, bulleted/numbered lists), live word count, and delete owned documents.
- **Safe Save & Optimistic Concurrency**: Manual Save button and `Ctrl/Cmd + S` shortcut with version checking (`409 Conflict` if another collaborator saved first) and server-side `nh3` HTML sanitization.
- **File Imports (`.txt` / `.md`, max 1 MB)**: Import UTF-8 `.txt` (converted line-by-line to `<p>`) and `.md` (rendered via `Markdown` and sanitized via `nh3`) files up to `1,000,000` bytes.
- **Sharing & Public Links**:
  - Share edit access with other users by username.
  - Toggle a document between Private and Public Link (creates/deletes a public `document.md` GitHub Gist when `GITHUB_TOKEN` is configured), plus a read-only `/s/<uuid:token>/` view route.
- **AI Writing Assistant (`✨ AI`)**: Ask `gemini-3.5-flash-lite` to draft new text or edit the currently selected text directly inside the editor.

## Local Setup & Run

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create `docs/.env` (ignored by git) with your local configuration:

```env
DEBUG=1
SECRET_KEY=replace-with-a-random-secret-key
GEMINI_API_KEY=your-gemini-api-key
GITHUB_TOKEN=your-github-personal-access-token
```

Run migrations, seed the demo accounts, and start the development server:

```bash
python manage.py migrate
python manage.py seed
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.
Seeded demo accounts: `alice`, `bob`, `carol` (password: `demo12345`).

## Running Automated Tests

```bash
.venv/bin/python manage.py test -v 2
```

Tests cover authentication and signup, document creation, `.txt`/`.md` imports (including invalid extension and >1 MB size checks), optimistic version conflict (`409`) and XSS sanitization, user-to-user sharing and access controls, mocked GitHub Gist public/private link toggling, `/s/<uuid:token>/` public view, and mocked AI assist.

## Testing Sharing & Public Links Manually

1. **User-to-user sharing**:
   - Sign in as `alice` (or create a new account), create a document, and save changes (`Ctrl/Cmd + S`).
   - In the **Share document** panel below the editor, enter `bob` and click **Share with edit access**.
   - Sign out and sign in as `bob` (or open a second browser/incognito session). The document appears under **Shared with me** in the sidebar with edit & save access, while only `alice` can share, delete, or change link visibility.
2. **Public / Private link toggle**:
   - Ensure `GITHUB_TOKEN` (with `gist` scope) is set in `docs/.env` or environment variables.
   - As the document owner (`alice`), click **Make Public Link** to publish a public Gist and display the copyable link.
   - Click **Make Private** to delete the Gist and return the document to private access.

## Deployment (Render)

- **Build command**: `./build.sh`
- **Start command**: `gunicorn docsite.wsgi:application`
- **Environment variables**: `SECRET_KEY`, `GEMINI_API_KEY`, `GITHUB_TOKEN`, `DEBUG=0`
