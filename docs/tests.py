import json
import os
import uuid
from unittest.mock import MagicMock, patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from .models import Document


class AuthTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username="alice", password="Password123!")

    def test_unauthenticated_redirects_to_login(self):
        res = self.client.get("/")
        self.assertRedirects(res, "/login/?next=/")

    def test_login_valid_and_invalid(self):
        bad = self.client.post("/login/", {"username": "alice", "password": "wrong"})
        self.assertEqual(bad.status_code, 200)
        self.assertFalse(bad.wsgi_request.user.is_authenticated)

        good = self.client.post("/login/", {"username": "alice", "password": "Password123!"})
        self.assertRedirects(good, "/")
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "alice")

    def test_signup_creates_user_and_logs_in(self):
        res = self.client.post(
            "/signup/",
            {
                "username": "newuser",
                "password1": "StrongPass99!",
                "password2": "StrongPass99!",
            },
        )
        self.assertRedirects(res, "/")
        self.assertTrue(User.objects.filter(username="newuser").exists())
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertContains(home, "newuser")


class DocumentWorkflowTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username="alice", password="Password123!")
        self.bob = User.objects.create_user(username="bob", password="Password123!")
        self.carol = User.objects.create_user(username="carol", password="Password123!")

    def test_create_document_and_upload_imports(self):
        self.client.login(username="alice", password="Password123!")

        res = self.client.post("/new/")
        self.assertEqual(res.status_code, 302)
        doc = Document.objects.get(owner=self.alice)
        self.assertEqual(res["Location"], f"/d/{doc.pk}/")
        self.assertEqual(doc.version, 1)

        md_file = SimpleUploadedFile("notes.md", b"# Heading\n\nHello **world**", content_type="text/markdown")
        md_res = self.client.post("/upload/", {"file": md_file})
        self.assertEqual(md_res.status_code, 302)
        md_doc = Document.objects.get(owner=self.alice, title="notes")
        self.assertIn("<h1>Heading</h1>", md_doc.content)
        self.assertIn("<strong>world</strong>", md_doc.content)

        txt_file = SimpleUploadedFile("plain.txt", b"Line 1\nLine 2", content_type="text/plain")
        txt_res = self.client.post("/upload/", {"file": txt_file})
        self.assertEqual(txt_res.status_code, 302)
        txt_doc = Document.objects.get(owner=self.alice, title="plain")
        self.assertEqual(txt_doc.content, "<p>Line 1</p><p>Line 2</p>")

        bad_ext = SimpleUploadedFile("bad.pdf", b"%PDF-1.4", content_type="application/pdf")
        bad_res = self.client.post("/upload/", {"file": bad_ext})
        self.assertEqual(bad_res.status_code, 400)

        oversized = SimpleUploadedFile("big.txt", b"a" * 1_000_001, content_type="text/plain")
        big_res = self.client.post("/upload/", {"file": oversized})
        self.assertEqual(big_res.status_code, 400)

    def test_save_optimistic_version_and_html_sanitization(self):
        self.client.login(username="alice", password="Password123!")
        doc = Document.objects.create(owner=self.alice, title="Initial", content="<p>v1</p>")

        save_res = self.client.post(
            f"/d/{doc.pk}/save/",
            data=json.dumps(
                {
                    "title": "Sprint Notes",
                    "content": '<p>Ship MVP</p><script>alert("xss")</script>',
                    "version": 1,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(save_res.status_code, 200)
        self.assertEqual(save_res.json()["version"], 2)

        doc.refresh_from_db()
        self.assertEqual(doc.title, "Sprint Notes")
        self.assertEqual(doc.version, 2)
        self.assertNotIn("<script>", doc.content)
        self.assertIn("<p>Ship MVP</p>", doc.content)

        # Stale version must fail with 409 and preserve existing content
        stale_res = self.client.post(
            f"/d/{doc.pk}/save/",
            data=json.dumps({"title": "Overwrite", "content": "<p>Stale</p>", "version": 1}),
            content_type="application/json",
        )
        self.assertEqual(stale_res.status_code, 409)
        doc.refresh_from_db()
        self.assertEqual(doc.title, "Sprint Notes")
        self.assertEqual(doc.version, 2)

        # Empty title rejected
        invalid_res = self.client.post(
            f"/d/{doc.pk}/save/",
            data=json.dumps({"title": "   ", "content": "<p>Test</p>", "version": 2}),
            content_type="application/json",
        )
        self.assertEqual(invalid_res.status_code, 400)

    def test_share_document_and_access_control(self):
        self.client.login(username="alice", password="Password123!")
        doc = Document.objects.create(owner=self.alice, title="Shared Plan", content="<p>Draft</p>")

        share_res = self.client.post(f"/d/{doc.pk}/share/", {"username": "bob"})
        self.assertRedirects(share_res, f"/d/{doc.pk}/")
        self.assertTrue(doc.shared_with.filter(pk=self.bob.pk).exists())

        # Self-share or unknown user rejected
        self_share = self.client.post(f"/d/{doc.pk}/share/", {"username": "alice"})
        self.assertEqual(self_share.status_code, 400)

        # Bob sees doc in accessible list, can view and save, but cannot share or delete
        self.client.logout()
        self.client.login(username="bob", password="Password123!")

        home_res = self.client.get("/")
        self.assertEqual(home_res.status_code, 200)
        self.assertContains(home_res, "Shared Plan")

        view_res = self.client.get(f"/d/{doc.pk}/")
        self.assertEqual(view_res.status_code, 200)

        bob_save = self.client.post(
            f"/d/{doc.pk}/save/",
            data=json.dumps({"title": "Shared Plan v2", "content": "<p>Bob edit</p>", "version": 1}),
            content_type="application/json",
        )
        self.assertEqual(bob_save.status_code, 200)
        self.assertEqual(bob_save.json()["version"], 2)

        bob_share = self.client.post(f"/d/{doc.pk}/share/", {"username": "carol"})
        self.assertEqual(bob_share.status_code, 403)

        bob_delete = self.client.post(f"/d/{doc.pk}/delete/")
        self.assertEqual(bob_delete.status_code, 404)

        # Carol (unshared) gets 404
        self.client.logout()
        self.client.login(username="carol", password="Password123!")
        self.assertEqual(self.client.get(f"/d/{doc.pk}/").status_code, 404)
        self.assertEqual(
            self.client.post(
                f"/d/{doc.pk}/save/",
                data=json.dumps({"title": "Hack", "content": "<p>No</p>", "version": 2}),
                content_type="application/json",
            ).status_code,
            404,
        )

    @patch("docs.views.github_gist_call")
    @patch.dict(os.environ, {"GITHUB_TOKEN": "test-github-token"})
    def test_toggle_public_and_private_link(self, mock_gist_call):
        self.client.login(username="alice", password="Password123!")
        doc = Document.objects.create(owner=self.alice, title="Public Doc", content="<p>Hello</p>")

        # Make public
        mock_gist_call.return_value = {
            "id": "gist123",
            "html_url": "https://gist.github.com/alice/gist123",
        }
        res_public = self.client.post(f"/d/{doc.pk}/toggle-link/")
        self.assertRedirects(res_public, f"/d/{doc.pk}/")

        doc.refresh_from_db()
        self.assertTrue(doc.is_public)
        self.assertEqual(doc.telegraph_path, "gist123")
        self.assertEqual(doc.public_url, "https://gist.github.com/alice/gist123")
        mock_gist_call.assert_called_once()
        self.assertEqual(mock_gist_call.call_args[0][0], "POST")
        self.assertEqual(mock_gist_call.call_args[0][1], "/gists")

        # Non-owner cannot toggle public link
        self.client.logout()
        self.client.login(username="bob", password="Password123!")
        self.assertEqual(self.client.post(f"/d/{doc.pk}/toggle-link/").status_code, 404)

        # Owner toggles back to private
        self.client.logout()
        self.client.login(username="alice", password="Password123!")
        mock_gist_call.reset_mock()
        mock_gist_call.return_value = {}
        res_private = self.client.post(f"/d/{doc.pk}/toggle-link/")
        self.assertRedirects(res_private, f"/d/{doc.pk}/")

        doc.refresh_from_db()
        self.assertFalse(doc.is_public)
        self.assertEqual(doc.telegraph_path, "")
        self.assertEqual(doc.public_url, "")
        mock_gist_call.assert_called_once_with("DELETE", "/gists/gist123", "test-github-token")

    def test_public_view_route(self):
        token = uuid.uuid4()
        doc = Document.objects.create(
            owner=self.alice,
            title="Public Token Doc",
            content="<p>Visible</p>",
            is_public=True,
            share_token=token,
        )
        res = self.client.get(f"/s/{token}/")
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Public Token Doc")

        doc.is_public = False
        doc.save(update_fields=["is_public"])
        self.assertEqual(self.client.get(f"/s/{token}/").status_code, 404)

    @patch("docs.views.genai.Client")
    def test_ai_assist_endpoint(self, mock_client_cls):
        self.client.login(username="alice", password="Password123!")

        bad = self.client.post("/ai/", data=json.dumps({"prompt": ""}), content_type="application/json")
        self.assertEqual(bad.status_code, 400)

        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = MagicMock(text="Improved text.")
        mock_client_cls.return_value = mock_client

        ok = self.client.post(
            "/ai/",
            data=json.dumps({"prompt": "Fix grammar", "selected_text": "helo wrld"}),
            content_type="application/json",
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["result"], "Improved text.")
        self.assertEqual(
            mock_client.models.generate_content.call_args.kwargs["model"],
            "gemini-3.5-flash-lite",
        )
