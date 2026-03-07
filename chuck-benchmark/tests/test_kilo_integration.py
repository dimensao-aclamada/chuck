"""
Unit tests for the kilo.ai integration.

All tests are fully offline — no real HTTP calls are made. urllib.request is
patched at the integration layer so tests run without a KILO_API_KEY.
"""

import json
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.integrations.kilo_ai import (
    KiloAIClient,
    KiloAIConfig,
    KiloAIError,
    KiloAuthError,
    KiloRateLimitError,
    KiloAPIError,
    _build_messages,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_api_response(content: str = "Hello!", model: str = "claude-sonnet-4-6") -> dict:
    return {
        "choices": [{"message": {"content": content}}],
        "model": model,
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
    }


def _make_mock_urlopen(response_dict: dict):
    """Return a context-manager mock that yields a response with .read()."""
    encoded = json.dumps(response_dict).encode("utf-8")
    cm = MagicMock()
    cm.__enter__ = MagicMock(return_value=MagicMock(read=MagicMock(return_value=encoded)))
    cm.__exit__ = MagicMock(return_value=False)
    return cm


def _make_http_error(code: int, body: dict | None = None) -> HTTPError:
    body_bytes = json.dumps(body or {"error": {"message": "error"}}).encode("utf-8")
    err = HTTPError(url="http://x", code=code, msg="err", hdrs={}, fp=None)
    err.read = MagicMock(return_value=body_bytes)
    return err


# ---------------------------------------------------------------------------
# KiloAIConfig
# ---------------------------------------------------------------------------

class TestKiloAIConfig(unittest.TestCase):

    def test_from_env_requires_api_key(self):
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("KILO_API_KEY", None)
            with self.assertRaises(KiloAuthError):
                KiloAIConfig.from_env()

    def test_from_env_reads_all_vars(self):
        env = {
            "KILO_API_KEY": "test-key",
            "KILO_MODEL": "gpt-4o",
            "KILO_BASE_URL": "https://custom.example.com/api",
        }
        with patch.dict(os.environ, env, clear=False):
            cfg = KiloAIConfig.from_env()
        self.assertEqual(cfg.api_key, "test-key")
        self.assertEqual(cfg.model, "gpt-4o")
        self.assertEqual(cfg.base_url, "https://custom.example.com/api")

    def test_from_env_uses_defaults(self):
        with patch.dict(os.environ, {"KILO_API_KEY": "k"}, clear=False):
            os.environ.pop("KILO_MODEL", None)
            os.environ.pop("KILO_BASE_URL", None)
            cfg = KiloAIConfig.from_env()
        self.assertEqual(cfg.model, "claude-sonnet-4-6")
        self.assertIn("kilo.ai", cfg.base_url)


# ---------------------------------------------------------------------------
# _build_messages
# ---------------------------------------------------------------------------

class TestBuildMessages(unittest.TestCase):

    def test_with_context_produces_system_and_user(self):
        msgs = _build_messages("ctx", "prompt")
        self.assertEqual(len(msgs), 2)
        self.assertEqual(msgs[0]["role"], "system")
        self.assertIn("ctx", msgs[0]["content"])
        self.assertEqual(msgs[1]["role"], "user")
        self.assertEqual(msgs[1]["content"], "prompt")

    def test_without_context_produces_only_user(self):
        msgs = _build_messages("", "prompt")
        self.assertEqual(len(msgs), 1)
        self.assertEqual(msgs[0]["role"], "user")

    def test_context_embedded_in_system(self):
        msgs = _build_messages("SNAP_CONTENT", "do something")
        self.assertIn("SNAP_CONTENT", msgs[0]["content"])


# ---------------------------------------------------------------------------
# KiloAIClient.send_context — happy path
# ---------------------------------------------------------------------------

class TestKiloAIClientSendContext(unittest.TestCase):

    def _client(self, **kwargs) -> KiloAIClient:
        cfg = KiloAIConfig(api_key="test-key", **kwargs)
        return KiloAIClient(cfg)

    @patch("src.integrations.kilo_ai.urllib.request.urlopen")
    def test_successful_response(self, mock_urlopen):
        mock_urlopen.return_value = _make_mock_urlopen(_make_api_response("OK"))
        client = self._client()
        resp = client.send_context(context="ctx", prompt="hi")
        self.assertEqual(resp.content, "OK")
        self.assertEqual(resp.model, "claude-sonnet-4-6")
        self.assertIn("prompt_tokens", resp.usage)

    @patch("src.integrations.kilo_ai.urllib.request.urlopen")
    def test_model_override(self, mock_urlopen):
        mock_urlopen.return_value = _make_mock_urlopen(_make_api_response(model="gpt-4o"))
        client = self._client()
        resp = client.send_context(context="", prompt="hi", model="gpt-4o")
        # Verify the request body used the override model
        call_args = mock_urlopen.call_args
        req = call_args[0][0]
        body = json.loads(req.data.decode("utf-8"))
        self.assertEqual(body["model"], "gpt-4o")

    @patch("src.integrations.kilo_ai.urllib.request.urlopen")
    def test_authorization_header_sent(self, mock_urlopen):
        mock_urlopen.return_value = _make_mock_urlopen(_make_api_response())
        client = self._client()
        client.send_context(context="", prompt="hi")
        req = mock_urlopen.call_args[0][0]
        self.assertEqual(req.get_header("Authorization"), "Bearer test-key")


# ---------------------------------------------------------------------------
# KiloAIClient — error handling
# ---------------------------------------------------------------------------

class TestKiloAIClientErrors(unittest.TestCase):

    def _client(self, max_retries: int = 1, retry_delay: float = 0) -> KiloAIClient:
        cfg = KiloAIConfig(api_key="k", max_retries=max_retries, retry_delay=retry_delay)
        return KiloAIClient(cfg)

    @patch("src.integrations.kilo_ai.urllib.request.urlopen")
    def test_401_raises_auth_error(self, mock_urlopen):
        mock_urlopen.side_effect = _make_http_error(401)
        with self.assertRaises(KiloAuthError):
            self._client().send_context("", "hi")

    @patch("src.integrations.kilo_ai.urllib.request.urlopen")
    def test_403_raises_auth_error(self, mock_urlopen):
        mock_urlopen.side_effect = _make_http_error(403)
        with self.assertRaises(KiloAuthError):
            self._client().send_context("", "hi")

    @patch("src.integrations.kilo_ai.urllib.request.urlopen")
    def test_400_raises_api_error(self, mock_urlopen):
        mock_urlopen.side_effect = _make_http_error(400)
        with self.assertRaises(KiloAPIError):
            self._client().send_context("", "hi")

    @patch("src.integrations.kilo_ai.time.sleep", return_value=None)
    @patch("src.integrations.kilo_ai.urllib.request.urlopen")
    def test_429_retries_then_raises_rate_limit(self, mock_urlopen, _sleep):
        mock_urlopen.side_effect = _make_http_error(429)
        with self.assertRaises(KiloRateLimitError):
            self._client(max_retries=3).send_context("", "hi")
        self.assertEqual(mock_urlopen.call_count, 3)

    @patch("src.integrations.kilo_ai.time.sleep", return_value=None)
    @patch("src.integrations.kilo_ai.urllib.request.urlopen")
    def test_500_retries_then_raises(self, mock_urlopen, _sleep):
        mock_urlopen.side_effect = _make_http_error(500)
        with self.assertRaises(KiloAIError):
            self._client(max_retries=2).send_context("", "hi")
        self.assertEqual(mock_urlopen.call_count, 2)

    @patch("src.integrations.kilo_ai.time.sleep", return_value=None)
    @patch("src.integrations.kilo_ai.urllib.request.urlopen")
    def test_network_error_retries(self, mock_urlopen, _sleep):
        mock_urlopen.side_effect = URLError("connection refused")
        with self.assertRaises(KiloAIError):
            self._client(max_retries=2).send_context("", "hi")
        self.assertEqual(mock_urlopen.call_count, 2)

    @patch("src.integrations.kilo_ai.time.sleep", return_value=None)
    @patch("src.integrations.kilo_ai.urllib.request.urlopen")
    def test_retry_succeeds_on_second_attempt(self, mock_urlopen, _sleep):
        ok_response = _make_mock_urlopen(_make_api_response("recovered"))
        mock_urlopen.side_effect = [_make_http_error(503), ok_response]
        client = self._client(max_retries=2)
        resp = client.send_context("", "hi")
        self.assertEqual(resp.content, "recovered")
        self.assertEqual(mock_urlopen.call_count, 2)

    @patch("src.integrations.kilo_ai.urllib.request.urlopen")
    def test_malformed_response_raises(self, mock_urlopen):
        bad = {"unexpected": "shape"}
        mock_urlopen.return_value = _make_mock_urlopen(bad)
        with self.assertRaises(KiloAIError):
            self._client().send_context("", "hi")

    @patch("src.integrations.kilo_ai.time.sleep", return_value=None)
    @patch("src.integrations.kilo_ai.urllib.request.urlopen")
    def test_auth_error_not_retried(self, mock_urlopen, _sleep):
        mock_urlopen.side_effect = _make_http_error(401)
        with self.assertRaises(KiloAuthError):
            self._client(max_retries=3).send_context("", "hi")
        # Must not retry auth errors
        self.assertEqual(mock_urlopen.call_count, 1)


# ---------------------------------------------------------------------------
# KiloAIClient.health_check
# ---------------------------------------------------------------------------

class TestKiloAIClientHealthCheck(unittest.TestCase):

    @patch("src.integrations.kilo_ai.urllib.request.urlopen")
    def test_returns_true_on_success(self, mock_urlopen):
        mock_urlopen.return_value = _make_mock_urlopen(_make_api_response())
        client = KiloAIClient(KiloAIConfig(api_key="k"))
        self.assertTrue(client.health_check())

    @patch("src.integrations.kilo_ai.urllib.request.urlopen")
    def test_raises_on_auth_failure(self, mock_urlopen):
        mock_urlopen.side_effect = _make_http_error(401)
        client = KiloAIClient(KiloAIConfig(api_key="bad"))
        with self.assertRaises(KiloAuthError):
            client.health_check()


if __name__ == "__main__":
    unittest.main()
