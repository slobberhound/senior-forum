from unittest.mock import patch
from django.test import TestCase
from category_suggest import suggest


class CategorySuggestEngineTests(TestCase):
    def test_fake_provider_selection(self):
        categories = [
            {"id": 1, "name": "General", "description": "General talk"},
            {"id": 2, "name": "Support", "description": "Support talk"},
        ]
        with (
            patch("category_suggest.suggest.PROVIDER", "fake"),
            patch("category_suggest.suggest.MODEL", "test"),
            patch("category_suggest.suggest.API_KEY", "key"),
        ):
            choice, debug = suggest.choose(
                categories, "Looking for support groups", "Need details on meetings."
            )
            self.assertEqual(choice, "2")
            self.assertIn("provider", debug)

    def test_unknown_provider_raises_error(self):
        with patch("category_suggest.suggest.PROVIDER", "unsupported-provider"):
            with self.assertRaises(suggest.SuggestionError):
                suggest.choose(
                    [{"id": 1, "name": "General"}], "Title", "Body content here"
                )
