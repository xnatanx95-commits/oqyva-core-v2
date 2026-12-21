import unittest
from unittest.mock import patch

from app.router import analyze_request


class FakeProvider:
    def __init__(self):
        self.system_prompt = None
        self.user_message = None

    def generate(self, system_prompt, user_message):
        self.system_prompt = system_prompt
        self.user_message = user_message
        return "Test response"


class RouterTests(unittest.TestCase):
    def test_returns_provider_response_and_selected_language(self):
        provider = FakeProvider()
        with patch("app.router.get_provider", return_value=provider):
            result = analyze_request("שלום", language="he")

        self.assertEqual(result["response"], "Test response")
        self.assertIn("Hebrew", provider.system_prompt)
        self.assertIn("שלום", provider.user_message)

    def test_explicit_user_language_instruction_is_preserved(self):
        provider = FakeProvider()
        with patch("app.router.get_provider", return_value=provider):
            analyze_request("Please answer in Spanish", language="he")

        self.assertIn("Follow explicit language requests", provider.system_prompt)

    def test_saved_context_is_marked_as_context_not_current_request(self):
        provider = FakeProvider()
        with patch("app.router.get_provider", return_value=provider):
            analyze_request("What should I do next?", memory="User likes concise answers.")

        self.assertIn("User-approved saved context", provider.user_message)
        self.assertIn("Current request:", provider.user_message)
        self.assertIn("What should I do next?", provider.user_message)


if __name__ == "__main__":
    unittest.main()
