"""Gemini client with retries. Returns None on failure so callers can fall back."""

import logging
import time

from . import config

log = logging.getLogger(__name__)


class GeminiClient:
    def __init__(self, api_key: str, model: str):
        from google import genai  # imported here so offline mode works without the SDK
        from google.genai import types

        self._types = types
        self.client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=config.LLM_TIMEOUT_SECONDS * 1000),
        )
        self.model = model

    def generate(self, prompt: str) -> str | None:
        for attempt in range(1, config.LLM_MAX_RETRIES + 2):
            try:
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                    config=self._types.GenerateContentConfig(temperature=0.2),
                )
                text = (response.text or "").strip()
                if text:
                    return text
                log.warning("Empty response from model (attempt %d)", attempt)
            except Exception as exc:  # network, quota, auth, safety block
                log.warning("Gemini call failed (attempt %d): %s", attempt, exc)
            time.sleep(min(2 ** attempt, 8))
        return None


def get_client(offline: bool = False) -> GeminiClient | None:
    """Return a live client, or None to use the offline (extractive) mode."""
    if offline:
        return None
    if not config.GEMINI_API_KEY:
        log.warning("GEMINI_API_KEY not set; using offline mode.")
        return None
    try:
        return GeminiClient(config.GEMINI_API_KEY, config.GEMINI_MODEL)
    except Exception as exc:
        log.warning("Could not start Gemini client (%s); using offline mode.", exc)
        return None
