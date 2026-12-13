# AI Workflow

## AI Tools Used

- **Claude / Gemini (via IDE & Antigravity agent)**: Used as a pair-programming assistant across scaffolding, UI polish, test writing, and deployment preparation.

## Where AI Sped Up Implementation

- **Initial Django scaffold**: Rapidly drafted `Document` model fields, view endpoints (`new`, `upload`, `save`, `share`, `delete_doc`), URL routing, and `seed` management command.
- **Frontend templates & CSS**: Generated clean, responsive layouts for `login.html`, `signup.html`, `editor.html`, and `public_doc.html`, including the sticky formatting toolbar, sidebar filter, word counter, and quick-fill demo login chips.
- **Testing & deployment prep**: Helped expand `docs/tests.py` to cover auth, optimistic locking, `nh3` sanitization, access control, and mocked external APIs, as well as generating `build.sh` and submission documentation.

## What Was Modified or Rejected

- **Kept `gemini-3.5-flash-lite` model choice**: Preserved the explicit `model="gemini-3.5-flash-lite"` call in `docs/views.py` rather than adopting generic older model names from boilerplate snippets.
- **Lightweight `docs/.env` loader in `docsite/settings.py`**: Kept the built-in `Path` line parser in `settings.py` (with `os.environ.setdefault`) instead of adding an extra `python-dotenv` dependency, while ensuring `docs/.env` is excluded in `.gitignore`.
- **Switched public link backend to GitHub Gist + `certifi`**: Instead of relying on external services or unverified SSL defaults, implemented `github_gist_call` with `ssl.create_default_context(cafile=certifi.where())` in `docs/views.py` to fix macOS Python SSL certificate verification errors when creating/deleting public Gists.
- **Caught deployment gaps during local verification**: Running `collectstatic` and `gunicorn --check-config` locally surfaced that `docsite/wsgi.py` was missing and `"django.contrib.staticfiles"` was omitted from `INSTALLED_APPS`. Added both so Render's `./build.sh` and `gunicorn docsite.wsgi:application` execute cleanly.

## How Correctness & UX Were Verified

- **Automated test suite**: Ran `.venv/bin/python manage.py test -v 2` — all 9 tests pass covering authentication/signup, document creation, `.txt`/`.md` upload validation, optimistic concurrency `409` conflicts, `nh3` XSS stripping, owner vs. shared vs. unauthorized (`404`/`403`) access, mocked public/private Gist toggling, `/s/<uuid:token>/`, and mocked AI generation.
- **Production build & WSGI check**: Verified `.venv/bin/python manage.py collectstatic --no-input` and `.venv/bin/gunicorn docsite.wsgi:application --check-config` exit cleanly with code `0`.
- **Manual browser verification**: Checked login/signup flows, rich-text toolbar formatting, `Ctrl/Cmd + S` save indicator states, and two-user sharing visibility (`alice` and `bob`).
