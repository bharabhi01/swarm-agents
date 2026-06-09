from __future__ import annotations

import json
import random
import time
from typing import Any, Optional

from swarm.config import Settings
from swarm.observability import ObservabilityStore, track_agent_call

_RETRYABLE_CODES = {429, 500, 503, 504}


class LLMClient:
    def __init__(self, settings: Settings, store: ObservabilityStore) -> None:
        self.settings = settings
        self.store = store
        self._client = None
        if settings.gemini_api_key:
            from google import genai

            self._client = genai.Client(api_key=settings.gemini_api_key)

    @property
    def available(self) -> bool:
        return self._client is not None

    def complete_json(
        self,
        *,
        run_id: str,
        agent_name: str,
        system: str,
        user: str,
        model: Optional[str] = None,
    ) -> Any:
        if not self._client:
            raise RuntimeError("Gemini API key not configured")

        models = [model or self.settings.gemini_model]
        fallback = self.settings.gemini_model_fallback
        if fallback and fallback not in models:
            models.append(fallback)

        with track_agent_call(
            self.store, run_id=run_id, agent_name=agent_name, model=models[0]
        ) as usage:
            response, chosen_model = self._generate_with_fallback(
                models=models,
                user=user,
                system=system,
            )
            usage["model"] = chosen_model  # type: ignore[typeddict-unknown-key]
            text = response.text or ""
            usage["output"] = text

            metadata = getattr(response, "usage_metadata", None)
            if metadata:
                usage["input_tokens"] = getattr(metadata, "prompt_token_count", 0) or 0
                usage["output_tokens"] = getattr(metadata, "candidates_token_count", 0) or 0

            return self._parse_json(text)

    def _generate_with_fallback(self, *, models: list[str], user: str, system: str):
        last_error: Exception | None = None
        for model in models:
            try:
                return self._generate_with_retry(model=model, user=user, system=system), model
            except Exception as exc:
                last_error = exc
        raise RuntimeError(f"Gemini request failed for all models: {last_error}")

    def _generate_with_retry(self, *, model: str, user: str, system: str):
        delays = [2.0, 5.0, 10.0]
        last_error: Exception | None = None
        for attempt, delay in enumerate(delays):
            try:
                return self._client.models.generate_content(
                    model=model,
                    contents=user,
                    config={
                        "system_instruction": system,
                        "response_mime_type": "application/json",
                    },
                )
            except Exception as exc:
                last_error = exc
                code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
                message = str(exc)
                retryable = code in _RETRYABLE_CODES or any(
                    token in message for token in ("503", "429", "UNAVAILABLE", "RESOURCE_EXHAUSTED")
                )
                if not retryable or attempt >= len(delays) - 1:
                    raise
                time.sleep(delay + random.uniform(0, 1.0))
        raise RuntimeError(f"Gemini request failed after retries: {last_error}")

    @staticmethod
    def _parse_json(text: str) -> Any:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            cleaned = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
        return json.loads(cleaned)
