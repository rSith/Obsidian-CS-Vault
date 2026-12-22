"""Fakes for tests: no network, no API key, no cost, instant and deterministic."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from pydantic import BaseModel, ValidationError

from .llm_client import LLMResult


@dataclass
class FakeLLM:
    """Implements the same .generate(...) as GeminiClient.

    `responder(model, system, user) -> str` decides what text to "return".
    Every call is recorded in `.calls` so tests can assert on the prompts sent.
    """

    responder: Callable[[str, str | None, str], str]
    tokens_per_char: float = 0.25
    calls: list[dict] = field(default_factory=list)

    def generate(self, *, model, user, system=None, schema=None, temperature=None,
                 max_output_tokens=None, thinking_level=None, log_context=None) -> LLMResult:
        self.calls.append({"model": model, "system": system, "user": user, "schema": schema})
        text = self.responder(model, system, user)
        result = LLMResult(
            text=text, model=model,
            input_tokens=int(len((system or "") + user) * self.tokens_per_char),
            output_tokens=int(len(text) * self.tokens_per_char),
            latency_ms=1.0,
        )
        if schema is not None:
            try:
                result.parsed = schema.model_validate_json(text)
            except ValidationError as exc:
                result.error = f"schema_validation: {exc.errors()[0]['msg']}"
        return result


class FakeSDKResponse:
    """Looks enough like google.genai's GenerateContentResponse for llm_client tests."""

    def __init__(self, text: str, prompt_tokens=10, output_tokens=5, thinking_tokens=0):
        self.text = text
        self.usage_metadata = type("Usage", (), {
            "prompt_token_count": prompt_tokens,
            "candidates_token_count": output_tokens,
            "thoughts_token_count": thinking_tokens,
        })()


class FakeAPIError(Exception):
    """Mimics google.genai.errors.APIError, which carries an HTTP `code`."""

    def __init__(self, code: int, message: str = "fake error"):
        super().__init__(message)
        self.code = code


class FakeSDKClient:
    """Stands in for genai.Client. `script` is a list of responses or exceptions,
    returned/raised one per call, so a test can say "fail with 429 twice, then succeed"."""

    def __init__(self, script: list):
        self.script = list(script)
        self.calls: list[dict] = []
        self.models = self   # so .models.generate_content works

    def generate_content(self, *, model, contents, config):
        self.calls.append({"model": model, "contents": contents, "config": config})
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item
