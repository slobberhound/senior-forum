import json
import unittest

from ai_moderation.analyzer import (
    build_messages,
    parse_moderation_response,
)


class AnalyzerTests(unittest.TestCase):
    def test_build_messages_creates_system_and_user_messages(self):
        messages = build_messages("I need help caring for my grandmother.")

        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0]["role"], "system")
        self.assertEqual(messages[1]["role"], "user")
        self.assertIn("grandmother", messages[1]["content"])

    def test_build_messages_rejects_empty_post(self):
        with self.assertRaises(ValueError):
            build_messages("   ")

    def test_accepts_flagged_result(self):
        response = json.dumps({
            "flagged": True,
            "categories": ["harassment"],
            "reason": "The post contains targeted harassment.",
            "confidence": 0.91,
        })

        result = parse_moderation_response(response)

        self.assertTrue(result["flagged"])
        self.assertEqual(result["status"], "pending_review")
        self.assertEqual(result["categories"], ["harassment"])

    def test_accepts_normal_caregiver_discussion(self):
        response = json.dumps({
            "flagged": False,
            "categories": [],
            "reason": "The post describes a caregiving experience.",
            "confidence": 0.98,
        })

        result = parse_moderation_response(response)

        self.assertFalse(result["flagged"])
        self.assertEqual(result["status"], "not_flagged")

    def test_rejects_invalid_json(self):
        with self.assertRaises(ValueError):
            parse_moderation_response("not valid JSON")

    def test_rejects_unknown_category(self):
        response = json.dumps({
            "flagged": True,
            "categories": ["spam_category"],
            "reason": "Potential concern.",
            "confidence": 0.8,
        })

        with self.assertRaises(ValueError):
            parse_moderation_response(response)

    def test_rejects_flagged_result_without_category(self):
        response = json.dumps({
            "flagged": True,
            "categories": [],
            "reason": "Potential concern.",
            "confidence": 0.8,
        })

        with self.assertRaises(ValueError):
            parse_moderation_response(response)

    def test_rejects_invalid_confidence(self):
        response = json.dumps({
            "flagged": False,
            "categories": [],
            "reason": "No concern identified.",
            "confidence": 1.5,
        })

        with self.assertRaises(ValueError):
            parse_moderation_response(response)

    def test_rejects_missing_fields(self):
        response = json.dumps({
            "flagged": False,
            "categories": [],
        })

        with self.assertRaises(ValueError):
            parse_moderation_response(response)


if __name__ == "__main__":
    unittest.main()
