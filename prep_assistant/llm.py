"""Gemini client built with LangChain. Returns None on failure so callers can fall back."""

import logging
import time

from . import config

log = logging.getLogger(__name__)


class GeminiClient:
    def __init__(self, api_key: str, model: str):
        # Imported here so offline mode works without loading the Gemini package.
        from langchain_core.output_parsers import StrOutputParser
        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            model=model,
            api_key=api_key,
            timeout=config.LLM_TIMEOUT_SECONDS,
            max_retries=1,  # retries are handled below, so don't retry twice
        )
        self.chain = llm | StrOutputParser()  # send the prompt, get plain text back

    def generate(self, prompt: str) -> str | None:
        for attempt in range(1, config.LLM_MAX_RETRIES + 2):
            try:
                text = (self.chain.invoke(prompt) or "").strip()
                if text:
                    return text
                log.warning("Empty response from model (attempt %d)", attempt)
            except Exception as exc:  # network, quota, auth, safety block
                log.warning("Gemini call failed (attempt %d): %s", attempt, exc)
            if attempt <= config.LLM_MAX_RETRIES:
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
