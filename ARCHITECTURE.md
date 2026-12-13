# Architecture Notes

## Prioritized Product Slice

Ajaia Docs is structured as a single **Django 5 monolith** (`docsite` project + `docs` app) focused on shipping a reliable, secure core document workflow within assignment time constraints:

- Authentication (`login`, `signup`, `logout`)
- Document lifecycle (`new`, `upload` `.txt`/`.md`, `edit`, `save`, `delete`)
- Collaboration via username sharing and public link toggling
- Inline AI writing assistance (`/ai/`)

Keeping everything in Django with server-rendered templates (`editor.html`, `login.html`, `signup.html`, `public_doc.html`) and vanilla JavaScript eliminates a separate frontend build pipeline and keeps auth, CSRF protection, and ORM queries in one deployable unit.

## Key Design Decisions

### 1. Optimistic Concurrency Control
`Document` tracks an integer `version` field (starting at `1`). When the editor sends `POST /d/<pk>/save/` with `{title, content, version}`, the view runs an atomic conditional update:

```python
Document.objects.filter(pk=doc.pk, version=version).update(
    title=title, content=content, version=version + 1, updated=timezone.now()
)
```

If zero rows are updated, another user saved a newer version first. The server returns `409 Conflict` so the user does not silently overwrite someone else's work.

### 2. Server-Side HTML Sanitization
Because shared documents render HTML (`{{ doc.content|safe }}`) across multiple user accounts, stored XSS is a primary risk. All rich-text saves (`/save/`) and `.txt`/`.md` imports (`/upload/`) pass through `nh3.clean(html, tags=TAGS, attributes={})` with an explicit tag allowlist (`p`, `br`, `div`, `h1`, `h2`, `h3`, `b`, `strong`, `i`, `em`, `u`, `ul`, `ol`, `li`) and no allowed attributes. Paste events in the editor also insert plain text to keep markup clean.

### 3. Sharing & Public Link Architecture
- **Workspace sharing**: `Document.owner` (ForeignKey) and `Document.shared_with` (ManyToManyField). `get_doc(user, pk)` restricts access to `Q(owner=user) | Q(shared_with=user)` and returns `404` for unauthorized users so document existence is not leaked. Only the owner can share (`403` otherwise), delete, or toggle public links.
- **Public link publishing**: `toggle_link` calls the GitHub Gist API (`POST /gists` and `DELETE /gists/<id>`) using `urllib.request` with `ssl.create_default_context(cafile=certifi.where())`, storing the Gist URL in `public_url` and Gist ID in `telegraph_path`. A UUID `share_token` route (`/s/<uuid:token>/`) is also present for direct read-only rendering.

### 4. AI Writing Assistant
`POST /ai/` forwards the user's prompt (and optional highlighted `selected_text` captured via a saved DOM `Range`) to `google-genai` using `gemini-3.5-flash-lite` with a concise system instruction so the returned text can be inserted directly back into the editor selection.

## Intentional Tradeoffs

- **No real-time WebSocket editing**: Real-time CRDT/OT cursors (e.g., Django Channels + Yjs) were skipped in favor of manual/shortcut saves plus `version` conflict checks. This keeps infrastructure stateless and simple to deploy on standard WSGI (`gunicorn`).
- **No granular ACLs or share revocation**: Shared users receive full edit access (`save`), without separate viewer-only roles or a remove-collaborator button yet.
- **`contenteditable` + `execCommand`**: Used for zero-dependency formatting. While `execCommand` is deprecated, it keeps the editor self-contained; a production follow-up would swap in TipTap or ProseMirror.
- **SQLite on Render's ephemeral disk**: SQLite works cleanly for local development and demo walkthroughs, and `build.sh` runs `migrate` on deploy. However, Render's free web service filesystem is ephemeral—data and newly created accounts reset on redeploy or spin-down unless upgraded to PostgreSQL or a persistent disk.
