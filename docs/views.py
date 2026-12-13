import json
import os
import urllib.error
import urllib.request
from pathlib import Path
import markdown
import nh3
import ssl
import certifi
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db.models import Q
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.html import escape
from django.views.decorators.http import require_POST
from google import genai
from google.genai import types
from .models import Document

TAGS = {"p", "br", "div", "h1", "h2", "h3", "b", "strong", "i", "em", "u", "ul", "ol", "li"}
MAX_BYTES = 1_000_000


def clean(html):
    return nh3.clean(html, tags=TAGS, attributes={})


def get_doc(user, pk):
    allowed = Document.objects.filter(Q(owner=user) | Q(shared_with=user)).distinct()
    return get_object_or_404(allowed, pk=pk)


def page(request, doc=None, error="", status=200):
    return render(
        request,
        "editor.html",
        {
            "doc": doc,
            "error": error,
            "owned": request.user.owned.order_by("-updated"),
            "shared": request.user.shared.order_by("-updated"),
        },
        status=status,
    )


def github_gist_call(method, path, token, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "AjaiaDocs",
            "Content-Type": "application/json",
        },
    )
    ctx = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
        body = resp.read().decode("utf-8")
        return json.loads(body) if body else {}


def signup(request):
    if request.user.is_authenticated:
        return redirect("/")
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("/")
    else:
        form = UserCreationForm()
    return render(request, "signup.html", {"form": form})


@login_required
def index(request, pk=None):
    return page(request, get_doc(request.user, pk) if pk else None)


@login_required
@require_POST
def new(request):
    return redirect(f"/d/{Document.objects.create(owner=request.user).pk}/")


@login_required
@require_POST
def upload(request):
    f = request.FILES.get("file")
    if not f or Path(f.name).suffix.lower() not in (".txt", ".md"):
        return page(request, error="Choose a .txt or .md file.", status=400)
    if f.size > MAX_BYTES:
        return page(request, error="File must be 1 MB or smaller.", status=400)
    try:
        text = f.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        return page(request, error="File must be UTF-8 text.", status=400)
    if f.name.lower().endswith(".md"):
        html = markdown.markdown(text)
    else:
        html = "".join(f"<p>{escape(line) or '<br>'}</p>" for line in text.splitlines())
    doc = Document.objects.create(
        owner=request.user, title=Path(f.name).stem[:120], content=clean(html)
    )
    return redirect(f"/d/{doc.pk}/")


@login_required
@require_POST
def save(request, pk):
    doc = get_doc(request.user, pk)
    try:
        data = json.loads(request.body)
        title, content, version = data["title"].strip(), data["content"], int(data["version"])
        content = clean(content)
    except (ValueError, KeyError, TypeError, AttributeError):
        return JsonResponse({"error": "Invalid request."}, status=400)
    if not title or len(title) > 120:
        return JsonResponse({"error": "Title must be 1 to 120 characters."}, status=400)
    rows = Document.objects.filter(pk=doc.pk, version=version).update(
        title=title, content=content, version=version + 1, updated=timezone.now()
    )
    if not rows:
        return JsonResponse(
            {"error": "Someone else saved first. Copy your changes, then reload."},
            status=409,
        )
    return JsonResponse({"version": version + 1})


@login_required
@require_POST
def share(request, pk):
    doc = get_doc(request.user, pk)
    if doc.owner != request.user:
        return HttpResponseForbidden("Only the owner can share.")
    user = User.objects.filter(username=request.POST.get("username", "").strip()).first()
    if not user or user == request.user:
        return page(request, doc, "Enter another existing username.", 400)
    doc.shared_with.add(user)
    return redirect(f"/d/{doc.pk}/")


@login_required
@require_POST
def delete_doc(request, pk):
    doc = get_object_or_404(Document, pk=pk, owner=request.user)
    doc.delete()
    return redirect("/")


@login_required
@require_POST
def toggle_link(request, pk):
    doc = get_object_or_404(Document, pk=pk, owner=request.user)
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if not token:
        return page(request, doc, "GITHUB_TOKEN is not set in docs/.env.", 500)

    try:
        if not doc.is_public:
            title = doc.title or "Untitled document"
            body = f"# {title}\n\n{doc.content or '(Empty document)'}"
            res = github_gist_call(
                "POST",
                "/gists",
                token,
                {
                    "description": title,
                    "public": True,
                    "files": {"document.md": {"content": body}},
                },
            )
            doc.telegraph_path = res["id"]
            doc.public_url = res["html_url"]
            doc.is_public = True
        else:
            if doc.telegraph_path:
                try:
                    github_gist_call("DELETE", f"/gists/{doc.telegraph_path}", token)
                except urllib.error.HTTPError as e:
                    if e.code != 404:
                        raise
            doc.telegraph_path = ""
            doc.public_url = ""
            doc.is_public = False

        doc.save(update_fields=["is_public", "public_url", "telegraph_path"])
        return redirect(f"/d/{doc.pk}/")
    except Exception as e:
        return page(request, doc, f"Could not update public link: {e}", 500)


def public_view(request, token):
    doc = get_object_or_404(Document, share_token=token, is_public=True)
    return render(request, "public_doc.html", {"doc": doc})


@login_required
@require_POST
def ai_assist(request):
    try:
        data = json.loads(request.body)
    except ValueError:
        return JsonResponse({"error": "Invalid JSON."}, status=400)

    prompt = data.get("prompt", "").strip()
    selected_text = data.get("selected_text", "").strip()

    if not prompt:
        return JsonResponse({"error": "Prompt is required."}, status=400)

    full_input = (
        f"Instruction: {prompt}\n\nText to edit:\n{selected_text}"
        if selected_text
        else prompt
    )

    try:
        client = genai.Client()
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=full_input,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are a helpful writing assistant inside a document editor. "
                    "Return only the requested text with no extra commentary."
                )
            ),
        )
        return JsonResponse({"result": response.text})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)