"""Zero-dependency Google Gemini REST API client with structured JSON support."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any


class GeminiClientError(RuntimeError):
    """Raised when the Gemini API returns an error or invalid payload."""


class GeminiClient:
    """Lightweight client for the Gemini generateContent REST API."""

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.5-pro",
        timeout_sec: int = 120,
        max_retries: int = 3,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.timeout_sec = timeout_sec
        self.max_retries = max_retries

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.4,
    ) -> dict[str, Any]:
        """Call Gemini and parse a structured JSON response."""
        endpoint = f"{self.BASE_URL}/{self.model}:generateContent?key={self.api_key}"
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "responseMimeType": "application/json",
            },
        }
        raw = self._post_with_retry(endpoint, payload)
        text = self._extract_text(raw)
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise GeminiClientError(f"Gemini returned invalid JSON: {exc}\nRaw: {text[:400]}") from exc

    def _post_with_retry(self, url: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        last_err: Exception | None = None
        for attempt in range(self.max_retries):
            req = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="replace")
                last_err = GeminiClientError(f"HTTP {exc.code}: {err_body[:500]}")
                if exc.code in (429, 500, 502, 503, 504) and attempt + 1 < self.max_retries:
                    time.sleep(2 ** attempt)
                    continue
                raise last_err from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                last_err = GeminiClientError(f"Network error: {exc}")
                if attempt + 1 < self.max_retries:
                    time.sleep(2 ** attempt)
                    continue
                raise last_err from exc
        raise last_err or GeminiClientError("Unknown Gemini API failure")

    @staticmethod
    def _extract_text(response_json: dict[str, Any]) -> str:
        try:
            candidates = response_json["candidates"]
            parts = candidates[0]["content"]["parts"]
            return "".join(part.get("text", "") for part in parts).strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise GeminiClientError(f"Unexpected Gemini response shape: {response_json}") from exc
