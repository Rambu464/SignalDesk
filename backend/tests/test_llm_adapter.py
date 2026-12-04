from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from app.services.llm_adapter import LLMAdapter, LLMStructuredOutputError


class SamplePayload(BaseModel):
    title: str
    score: int


def _make_completion(content: str, prompt_tokens: int = 10, completion_tokens: int = 20):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
        usage=SimpleNamespace(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        ),
    )


class FakeOpenAIClient:
    def __init__(self, responses: list[str]):
        self._responses = list(responses)
        self.calls: list[dict] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        content = self._responses.pop(0)
        return _make_completion(content)


def test_complete_structured_parses_valid_json_and_tracks_metrics():
    client = FakeOpenAIClient(['{"title": "Isu Ekonomi", "score": 9}'])
    adapter = LLMAdapter(
        client=client,
        fast_model="deepseek-chat",
        reasoner_model="deepseek-reasoner",
    )

    result = adapter.complete_structured(
        tier="fast",
        system_prompt="Return JSON.",
        user_prompt="Analyze issue.",
        response_model=SamplePayload,
    )

    assert result.parsed == SamplePayload(title="Isu Ekonomi", score=9)
    assert result.model == "deepseek-chat"
    assert result.prompt_tokens == 10
    assert result.completion_tokens == 20
    assert result.latency_ms >= 0
    assert len(client.calls) == 1


def test_complete_structured_strips_markdown_json_fence():
    fenced = 'Here is the result:\n```json\n{"title": "MBG", "score": 8}\n```'
    client = FakeOpenAIClient([fenced])
    adapter = LLMAdapter(
        client=client,
        fast_model="deepseek-chat",
        reasoner_model="deepseek-reasoner",
    )

    result = adapter.complete_structured(
        tier="reasoner",
        system_prompt="Return JSON.",
        user_prompt="Analyze issue.",
        response_model=SamplePayload,
    )

    assert result.parsed == SamplePayload(title="MBG", score=8)
    assert result.model == "deepseek-reasoner"


def test_complete_structured_retries_on_invalid_json_and_succeeds():
    client = FakeOpenAIClient(
        [
            '{"title": "Bad", "score": "not-an-int"}',
            '{"title": "Fixed", "score": 7}',
        ]
    )
    adapter = LLMAdapter(
        client=client,
        fast_model="deepseek-chat",
        reasoner_model="deepseek-reasoner",
    )

    result = adapter.complete_structured(
        tier="fast",
        system_prompt="Return JSON.",
        user_prompt="Analyze issue.",
        response_model=SamplePayload,
        max_retries=2,
    )

    assert result.parsed == SamplePayload(title="Fixed", score=7)
    assert len(client.calls) == 2
    assert result.prompt_tokens == 20
    assert result.completion_tokens == 40


def test_complete_structured_raises_after_exhausting_retries():
    client = FakeOpenAIClient(["not json", "still not json", "nope"])
    adapter = LLMAdapter(
        client=client,
        fast_model="deepseek-chat",
        reasoner_model="deepseek-reasoner",
    )

    with pytest.raises(LLMStructuredOutputError):
        adapter.complete_structured(
            tier="fast",
            system_prompt="Return JSON.",
            user_prompt="Analyze issue.",
            response_model=SamplePayload,
            max_retries=2,
        )

    assert len(client.calls) == 3
