"""
Kilo.ai integration for Chuck.

Sends Chuck context (snap/patch output) to the Kilo Gateway API and returns
the model's response. The Kilo Gateway is OpenAI-compatible, so this client
uses standard HTTP requests against https://api.kilo.ai/api/gateway.

Configuration via environment variables:
    KILO_API_KEY   — required, your Kilo API key
    KILO_MODEL     — optional, default: claude-sonnet-4-6
    KILO_BASE_URL  — optional, override gateway base URL

Usage:
    from src.integrations import KiloAIClient

    client = KiloAIClient.from_env()
    response = client.send_context(context="...", prompt="Review this code")
    print(response.content)
"""

import json
import logging
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)

KILO_BASE_URL = "https://api.kilo.ai/api/gateway"
DEFAULT_MODEL = "claude-sonnet-4-6"
DEFAULT_MAX_RETRIES = 3
DEFAULT_RETRY_DELAY = 1.0  # seconds, doubles on each retry


class KiloAIError(Exception):
    """Base error for Kilo.ai integration failures."""


class KiloAuthError(KiloAIError):
    """Raised when authentication fails (401/403)."""


class KiloRateLimitError(KiloAIError):
    """Raised when the API rate limit is exceeded (429)."""


class KiloAPIError(KiloAIError):
    """Raised for other non-retryable API errors."""


@dataclass
class KiloAIConfig:
    api_key: str
    model: str = DEFAULT_MODEL
    base_url: str = KILO_BASE_URL
    max_retries: int = DEFAULT_MAX_RETRIES
    retry_delay: float = DEFAULT_RETRY_DELAY
    timeout: int = 60

    @classmethod
    def from_env(cls) -> "KiloAIConfig":
        """Build config from environment variables."""
        api_key = os.environ.get("KILO_API_KEY", "")
        if not api_key:
            raise KiloAuthError(
                "KILO_API_KEY environment variable is not set. "
                "Obtain a key at https://kilo.ai and export it."
            )
        return cls(
            api_key=api_key,
            model=os.environ.get("KILO_MODEL", DEFAULT_MODEL),
            base_url=os.environ.get("KILO_BASE_URL", KILO_BASE_URL),
        )


@dataclass
class KiloAIResponse:
    content: str
    model: str
    usage: dict = field(default_factory=dict)
    raw: dict = field(default_factory=dict)


def _build_messages(context: str, prompt: str) -> list[dict]:
    """
    Map Chuck context + user prompt to the chat messages format.

    Chuck context (snap or patch output) is sent as a system message so the
    model has full project awareness before addressing the user's prompt.
    """
    messages = []
    if context:
        messages.append({
            "role": "system",
            "content": (
                "You have been provided with a Chuck context snapshot of a "
                "software project. Use it to answer the user's request.\n\n"
                f"{context}"
            ),
        })
    messages.append({"role": "user", "content": prompt})
    return messages


class KiloAIClient:
    """
    Client for the Kilo Gateway API.

    The gateway is OpenAI-compatible: POST /chat/completions with a bearer
    token. Retries on transient errors (5xx, network failures) with
    exponential back-off. Does not retry auth or client errors.
    """

    def __init__(self, config: KiloAIConfig) -> None:
        self.config = config

    @classmethod
    def from_env(cls) -> "KiloAIClient":
        """Create a client using environment variables for configuration."""
        return cls(KiloAIConfig.from_env())

    def send_context(
        self,
        context: str,
        prompt: str,
        model: Optional[str] = None,
        max_tokens: int = 4096,
    ) -> KiloAIResponse:
        """
        Send Chuck context and a user prompt to Kilo.ai and return the response.

        Args:
            context: Chuck snap or patch output (markdown/XML/JSON string).
            prompt:  The user instruction or question.
            model:   Override the configured model for this call.
            max_tokens: Maximum tokens in the response.

        Returns:
            KiloAIResponse with the model's reply.

        Raises:
            KiloAuthError: API key is missing or invalid.
            KiloRateLimitError: Rate limit exceeded and retries exhausted.
            KiloAPIError: Non-retryable API error.
            KiloAIError: Network or other transient failure after all retries.
        """
        payload = {
            "model": model or self.config.model,
            "messages": _build_messages(context, prompt),
            "max_tokens": max_tokens,
        }
        return self._post_with_retry("/chat/completions", payload)

    def health_check(self) -> bool:
        """
        Verify connectivity and authentication with a minimal API call.

        Returns True if the API key is valid and the endpoint is reachable.
        Raises KiloAuthError or KiloAIError on failure.
        """
        payload = {
            "model": self.config.model,
            "messages": [{"role": "user", "content": "ping"}],
            "max_tokens": 1,
        }
        self._post_with_retry("/chat/completions", payload)
        return True

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _post_with_retry(self, path: str, payload: dict) -> KiloAIResponse:
        url = self.config.base_url.rstrip("/") + path
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}",
        }

        delay = self.config.retry_delay
        last_error: Exception = KiloAIError("No attempts made")

        for attempt in range(1, self.config.max_retries + 1):
            try:
                response = self._do_request(url, body, headers)
                logger.debug(
                    "kilo.ai request succeeded on attempt %d (model=%s)",
                    attempt,
                    payload.get("model"),
                )
                return response

            except KiloRateLimitError as exc:
                last_error = exc
                logger.warning(
                    "kilo.ai rate limit hit (attempt %d/%d), retrying in %.1fs",
                    attempt,
                    self.config.max_retries,
                    delay,
                )
                if attempt < self.config.max_retries:
                    time.sleep(delay)
                    delay *= 2

            except KiloAuthError:
                raise  # never retry auth failures

            except KiloAPIError:
                raise  # never retry client-side errors

            except (KiloAIError, OSError) as exc:
                last_error = exc
                logger.warning(
                    "kilo.ai transient error on attempt %d/%d: %s",
                    attempt,
                    self.config.max_retries,
                    exc,
                )
                if attempt < self.config.max_retries:
                    time.sleep(delay)
                    delay *= 2

        raise last_error

    def _do_request(self, url: str, body: bytes, headers: dict) -> KiloAIResponse:
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.config.timeout) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            self._handle_http_error(exc)
            raise  # unreachable but satisfies type checker
        except urllib.error.URLError as exc:
            raise KiloAIError(f"Network error reaching kilo.ai: {exc.reason}") from exc

        return self._parse_response(raw)

    @staticmethod
    def _handle_http_error(exc: urllib.error.HTTPError) -> None:
        code = exc.code
        try:
            body = json.loads(exc.read().decode("utf-8"))
            message = body.get("error", {}).get("message", str(exc))
        except Exception:
            message = str(exc)

        if code in (401, 403):
            raise KiloAuthError(f"Authentication failed ({code}): {message}")
        if code == 429:
            raise KiloRateLimitError(f"Rate limit exceeded: {message}")
        if 400 <= code < 500:
            raise KiloAPIError(f"Client error ({code}): {message}")
        # 5xx — treat as transient, let retry loop handle it
        raise KiloAIError(f"Server error ({code}): {message}")

    @staticmethod
    def _parse_response(raw: dict) -> KiloAIResponse:
        try:
            content = raw["choices"][0]["message"]["content"]
            model = raw.get("model", "")
            usage = raw.get("usage", {})
        except (KeyError, IndexError) as exc:
            raise KiloAIError(
                f"Unexpected response shape from kilo.ai: {exc}\n{raw}"
            ) from exc
        return KiloAIResponse(content=content, model=model, usage=usage, raw=raw)
