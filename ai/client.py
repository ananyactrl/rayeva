"""
Google Gemini AI client with structured JSON output.

Design goals
────────────
1. Single responsibility — only talks to the LLM.
2. Returns parsed Python dicts (not raw strings).
3. Every call is measurable (returns latency + token counts).
4. Uses Gemini's generous free tier (15 RPM, 1M tokens/day).
"""

import json
import re
import time
from typing import Any

from google import genai
from google.genai import types

from config.settings import get_settings


class AIClient:
    """Stateless Gemini helper — instantiate once, reuse everywhere."""

    def __init__(self) -> None:
        cfg = get_settings()
        self._client = genai.Client(api_key=cfg.gemini_api_key)
        self._model_name = cfg.gemini_model

    # ── public API ──────────────────────────────────────────────────

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
        max_tokens: int = 8192,
    ) -> dict[str, Any]:
        """
        Send a request to Gemini and return a dict with:
            {
                "data":       <parsed JSON from the model>,
                "raw":        <raw response string>,
                "prompt":     <the user prompt sent>,
                "model":      <model name>,
                "tokens":     <total tokens used>,
                "latency_ms": <round-trip time in ms>,
            }
        Raises ValueError if the model does not return valid JSON.
        """
        start = time.perf_counter()

        response = self._client.models.generate_content(
            model=self._model_name,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=temperature,
                max_output_tokens=max_tokens,
                response_mime_type="application/json",
            ),
        )

        latency_ms = int((time.perf_counter() - start) * 1000)
        raw_text = response.text or ""

        # Count tokens from usage metadata
        tokens = None
        if response.usage_metadata:
            tokens = (
                (response.usage_metadata.prompt_token_count or 0)
                + (response.usage_metadata.candidates_token_count or 0)
            )

        # Parse JSON — strip markdown fences if present
        clean_text = self._strip_markdown_fences(raw_text)
        try:
            parsed = json.loads(clean_text)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Model returned invalid JSON: {exc}\nRaw: {raw_text[:500]}"
            ) from exc

        return {
            "data": parsed,
            "raw": raw_text,
            "prompt": user_prompt,
            "model": self._model_name,
            "tokens": tokens,
            "latency_ms": latency_ms,
        }

    @staticmethod
    def _strip_markdown_fences(text: str) -> str:
        """Remove ```json ... ``` wrappers if the model adds them."""
        text = text.strip()
        text = re.sub(r"^```(?:json)?\s*\n?", "", text)
        text = re.sub(r"\n?```\s*$", "", text)
        return text.strip()
