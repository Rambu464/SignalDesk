from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from typing import Any, Generic, Literal, TypeVar

from openai import OpenAI
from pydantic import BaseModel, ValidationError

from app.config import settings

T = TypeVar("T", bound=BaseModel)

_FENCE_PATTERN = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)


class LLMStructuredOutputError(RuntimeError):
    """Raised when an LLM fails to return valid structured JSON after retries."""


@dataclass(slots=True)
class LLMResult(Generic[T]):
    parsed: T
    model: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int


def _extract_json_payload(raw_text: str) -> str:
    text = raw_text.strip()
    match = _FENCE_PATTERN.search(text)
    if match:
        return match.group(1).strip()
    return text


class LLMAdapter:
    def __init__(
        self,
        client: Any | None = None,
        fast_model: str | None = None,
        reasoner_model: str | None = None,
        timeout: float = 120.0,
    ) -> None:
        self._client = client or OpenAI(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_BASE_URL,
            timeout=timeout,
        )
        self.fast_model = fast_model or settings.LLM_STAGE1_MODEL
        self.reasoner_model = reasoner_model or settings.LLM_STAGE2_MODEL

    def resolve_model(self, tier: Literal["fast", "reasoner"]) -> str:
        return self.fast_model if tier == "fast" else self.reasoner_model

    def complete_structured(
        self,
        *,
        tier: Literal["fast", "reasoner"],
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
        max_retries: int = 2,
    ) -> LLMResult[T]:
        model = self.resolve_model(tier)
        schema_json = json.dumps(response_model.model_json_schema(), ensure_ascii=False)
        messages: list[dict[str, str]] = [
            {
                "role": "system",
                "content": (
                    f"{system_prompt}\n\n"
                    "Respond ONLY with valid JSON matching this JSON Schema:\n"
                    f"{schema_json}"
                ),
            },
            {"role": "user", "content": user_prompt},
        ]

        total_prompt_tokens = 0
        total_completion_tokens = 0
        started = time.perf_counter()
        last_error: Exception | None = None

        for _attempt in range(max_retries + 1):
            response = self._client.chat.completions.create(
                model=model,
                messages=messages,
            )
            usage = getattr(response, "usage", None)
            if usage is not None:
                total_prompt_tokens += getattr(usage, "prompt_tokens", 0) or 0
                total_completion_tokens += getattr(usage, "completion_tokens", 0) or 0

            raw_content = response.choices[0].message.content or ""
            cleaned = _extract_json_payload(raw_content)

            try:
                parsed = response_model.model_validate_json(cleaned)
                latency_ms = int((time.perf_counter() - started) * 1000)
                return LLMResult(
                    parsed=parsed,
                    model=model,
                    prompt_tokens=total_prompt_tokens,
                    completion_tokens=total_completion_tokens,
                    latency_ms=latency_ms,
                )
            except (ValidationError, ValueError) as exc:
                last_error = exc
                messages.append({"role": "assistant", "content": raw_content})
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "Your previous output failed JSON/schema validation with error:\n"
                            f"{exc}\n"
                            "Return ONLY valid JSON matching the required schema."
                        ),
                    }
                )

        raise LLMStructuredOutputError(
            f"Model '{model}' failed structured output validation after "
            f"{max_retries + 1} attempts: {last_error}"
        ) from last_error
