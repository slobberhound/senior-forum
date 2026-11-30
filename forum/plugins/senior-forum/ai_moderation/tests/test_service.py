import json
import unittest

from ai_moderation.provider import MockModerationProvider
from ai_moderation.service import review_post


class ModerationServiceTests(unittest.TestCase):
    def test_reviews_post_with_mock_provider(self):
        response = json.dumps({
            "flagged": True,
            "categories": ["harassment"],
            "reason": "The post contains targeted harassment.",
            "confidence": 0.91,
        })
        provider = MockModerationProvider(response)

        result = review_post(
            "A test post for moderator review.",
            provider,
        )

        self.assertTrue(result["flagged"])
        self.assertEqual(result["status"], "pending_review")
        self.assertEqual(len(provider.last_messages), 2)
        self.assertIn(
            "A test post for moderator review.",
            provider.last_messages[1]["content"],
        )

    def test_keeps_caregiving_discussion_unflagged(self):
        response = json.dumps({
            "flagged": False,
            "categories": [],
            "reason": "The post describes a caregiving experience.",
            "confidence": 0.98,
        })
        provider = MockModerationProvider(response)

        result = review_post(
            "I am looking for advice about caring for my grandmother.",
            provider,
        )

        self.assertFalse(result["flagged"])
        self.assertEqual(result["status"], "not_flagged")

    def test_rejects_invalid_provider_response(self):
        provider = MockModerationProvider("not valid JSON")

        with self.assertRaises(ValueError):
            review_post("A test post.", provider)

    def test_rejects_empty_post_before_calling_provider(self):
        provider = MockModerationProvider("{}")

        with self.assertRaises(ValueError):
            review_post("   ", provider)

        self.assertIsNone(provider.last_messages)


if __name__ == "__main__":
    unittest.main()
