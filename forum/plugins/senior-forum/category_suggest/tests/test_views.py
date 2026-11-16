import hashlib
import json
from unittest.mock import patch
from django.test import TestCase
from django.urls import reverse
from django.core.cache import cache
from misago.users.models import User
from misago.categories.models import Category
from category_suggest import suggest


class CategorySuggestViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="testuser", email="test@example.com", password="password"
        )
        cls.cat_support = Category.objects.create(
            name="Caregiver Support", slug="caregiver-support", description="Support"
        )

    def setUp(self):
        cache.clear()

    def test_suggest_requires_authentication(self):
        response = self.client.post(
            reverse("senior-suggest-category"),
            data={"title": "Test Title", "body": "Test body content here."},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    @patch("category_suggest.suggest.enabled", return_value=True)
    def test_suggest_invalid_json(self, mock_enabled):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("senior-suggest-category"),
            data="{invalid-json-syntax}",
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    @patch("category_suggest.suggest.enabled", return_value=True)
    def test_suggest_short_text(self, mock_enabled):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("senior-suggest-category"),
            data={"title": "", "body": ""},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    @patch("category_suggest.views._server_categories")
    def test_unmatched_categories_fallback(self, mock_server_categories):
        mock_server_categories.return_value = [
            {"id": 1, "name": "General", "description": "Gen"}
        ]
        self.client.force_login(self.user)
        with patch("category_suggest.suggest.enabled", return_value=True):
            response = self.client.post(
                reverse("senior-suggest-category"),
                data={
                    "title": "General discussion topic",
                    "body": "Talking about general things here.",
                    "categories": [{"id": 999, "name": "Nonexistent"}],
                },
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 200)

    @patch("category_suggest.views._server_categories")
    @patch("category_suggest.suggest.choose")
    def test_cache_hit_suggestion(self, mock_choose, mock_server_categories):
        cat_dict = {"id": self.cat_support.pk, "name": self.cat_support.name}
        mock_server_categories.return_value = [cat_dict]
        self.client.force_login(self.user)

        categories = mock_server_categories.return_value
        digest = hashlib.sha256(
            json.dumps(
                [
                    "Support group schedules",
                    "Where can I find meeting times?",
                    [c["id"] for c in categories],
                ]
            ).encode()
        ).hexdigest()
        cache.set(f"senior:suggest:{digest}", cat_dict)

        with (
            patch("category_suggest.suggest.enabled", return_value=True),
            patch("category_suggest.suggest.DEBUG", False),
        ):
            response = self.client.post(
                reverse("senior-suggest-category"),
                data={
                    "title": "Support group schedules",
                    "body": "Where can I find meeting times?",
                },
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 200)
            mock_choose.assert_not_called()

    @patch("category_suggest.views._server_categories")
    @patch("category_suggest.suggest.choose")
    def test_suggestion_error_handling(self, mock_choose, mock_server_categories):
        mock_server_categories.return_value = [
            {"id": self.cat_support.pk, "name": self.cat_support.name}
        ]
        err = suggest.SuggestionError("API failed")
        err.debug = {"error": "failed"}
        mock_choose.side_effect = err
        self.client.force_login(self.user)

        with patch("category_suggest.suggest.enabled", return_value=True):
            response = self.client.post(
                reverse("senior-suggest-category"),
                data={
                    "title": "Support group schedules",
                    "body": "Where can I find meeting times?",
                },
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 200)
            self.assertIsNone(response.json()["suggestion"])

    @patch("category_suggest.views._server_categories")
    @patch("category_suggest.suggest.choose")
    def test_successful_suggestion_endpoint(self, mock_choose, mock_server_categories):
        mock_server_categories.return_value = [
            {"id": self.cat_support.pk, "name": self.cat_support.name}
        ]
        mock_choose.return_value = (str(self.cat_support.pk), {"provider": "fake"})
        self.client.force_login(self.user)

        with patch("category_suggest.suggest.enabled", return_value=True):
            response = self.client.post(
                reverse("senior-suggest-category"),
                data={
                    "title": "Support group schedules",
                    "body": "Where can I find meeting times?",
                    "categories": [
                        {"id": self.cat_support.pk, "name": self.cat_support.name}
                    ],
                },
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["suggestion"]["id"], self.cat_support.pk)
