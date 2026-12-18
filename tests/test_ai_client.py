import os
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app.ai_client import GeminiClient, _friendly_error


class TestFriendlyError(unittest.TestCase):
    def test_network_drop(self):
        short, detail = _friendly_error(RuntimeError("Server disconnected without sending a response"))
        self.assertEqual(short, "Network Drop")
        self.assertIn("interrupted", detail.lower())

    def test_server_busy_503(self):
        short, _ = _friendly_error(RuntimeError("503 Service Unavailable: high demand"))
        self.assertEqual(short, "Server Busy")
        short_504, _ = _friendly_error(RuntimeError("504 DEADLINE_EXCEEDED: Deadline expired"))
        self.assertEqual(short_504, "Server Busy")

    def test_rate_limit_429(self):
        short, _ = _friendly_error(RuntimeError("429 RESOURCE_EXHAUSTED"))
        self.assertEqual(short, "Rate Limit")

    def test_auth_error(self):
        short, _ = _friendly_error(RuntimeError("403 API key not valid"))
        self.assertEqual(short, "Key Error")


class TestGeminiClient(unittest.TestCase):
    def test_missing_or_placeholder_key_raises(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False):
            with self.assertRaises(ValueError):
                GeminiClient()

        with patch.dict(os.environ, {"GEMINI_API_KEY": "your_actual_api_key_here"}, clear=False):
            with self.assertRaises(ValueError):
                GeminiClient()

    @patch("app.ai_client.genai.Client")
    def test_option_normalization_and_cache(self, mock_genai_client):
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = SimpleNamespace(text="Option B.")
        mock_genai_client.return_value = mock_client

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=False):
            client = GeminiClient(model="primary-model", fallback_model="fallback-model")
            first = client.get_answer("Q1?\nA. 1\nB. 2", "option_only")
            second = client.get_answer("Q1?\nA. 1\nB. 2", "option_only")

        self.assertEqual(first, "B")
        self.assertEqual(second, "B")
        self.assertEqual(mock_client.models.generate_content.call_count, 1)

    @patch("app.ai_client.genai.Client")
    def test_option_e_normalization(self, mock_genai_client):
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = SimpleNamespace(text="Option E.")
        mock_genai_client.return_value = mock_client

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=False):
            client = GeminiClient(model="primary-model", fallback_model="fallback-model")
            result = client.get_answer("Q?\nA. 1\nB. 2\nC. 3\nD. 4\nE. 5", "option_only")

        self.assertEqual(result, "E")

    @patch("app.ai_client.time.sleep", return_value=None)
    @patch("app.ai_client.genai.Client")
    def test_fallback_on_503(self, mock_genai_client, _mock_sleep):
        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = [
            RuntimeError("503 UNAVAILABLE"),
            SimpleNamespace(text="C"),
        ]
        mock_genai_client.return_value = mock_client

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=False):
            client = GeminiClient(model="primary-model", fallback_model="fallback-model")
            result = client.get_answer("Q2?\nA. 1\nC. 3", "option_only")

        self.assertEqual(result, "C")
        calls = mock_client.models.generate_content.call_args_list
        self.assertEqual(calls[0].kwargs["model"], "primary-model")
        self.assertEqual(calls[1].kwargs["model"], "fallback-model")

    @patch("app.ai_client.time.sleep", return_value=None)
    @patch("app.ai_client.genai.Client")
    def test_fallback_on_timeout(self, mock_genai_client, _mock_sleep):
        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = [
            TimeoutError("Request timed out after 15000ms"),
            TimeoutError("Request timed out after 15000ms"),
            SimpleNamespace(text="A"),
        ]
        mock_genai_client.return_value = mock_client

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=False):
            client = GeminiClient(model="primary-model", fallback_model="fallback-model")
            result = client.get_answer("Q3?\nA. Yes\nB. No", "option_only")

        self.assertEqual(result, "A")
        calls = mock_client.models.generate_content.call_args_list
        self.assertEqual(calls[0].kwargs["model"], "primary-model")
        self.assertEqual(calls[1].kwargs["model"], "primary-model")
        self.assertEqual(calls[2].kwargs["model"], "fallback-model")

    @patch("app.ai_client.genai.Client")
    def test_fallback_on_429_quota(self, mock_genai_client):
        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = [
            RuntimeError("429 RESOURCE_EXHAUSTED: quota exceeded"),
            SimpleNamespace(text="D"),
        ]
        mock_genai_client.return_value = mock_client

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=False):
            client = GeminiClient(model="primary-model", fallback_model="fallback-model")
            result = client.get_answer("Q4?\nA. 1\nD. 4", "option_only")

        self.assertEqual(result, "D")


if __name__ == "__main__":
    unittest.main()
