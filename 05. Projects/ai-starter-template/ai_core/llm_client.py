"""A small, reusable wrapper around the Gemini API (google-genai SDK).

Why a wrapper?  Every project in this guide needs the same five things around an
LLM call: a timeout, retries, structured output, usage/cost numbers and a log
line.  Writing them once here keeps the project code short and makes the LLM
easy to replace with a fake in tests.

Everything the rest of the code needs is the `LLM` protocol at the bottom:
anything with a `.generate(...)` method that returns an `LLMResult` will do.
"""
from __future__ import annotations

import json
import logging
import os
import random
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Protocol, TypeVar

import yaml
from pydantic import BaseModel, ValidationError

log = logging.getLogger("ai_core.llm")

T = TypeVar("T", bound=BaseModel)

# HTTP status codes that are worth retrying. 4xx codes other than 408/429 mean
# *our* request is wrong (bad key, bad schema), so retrying would only waste quota.
RETRYABLE_STATUS = {408, 429, 500, 502, 503, 504}


# --------------------------------------------------------------------------- #
# Result and error types
# --------------------------------------------------------------------------- #
@dataclass
class LLMResult:
    """Everything we want to know about one model call."""

    text: str                       # raw text the model returned
    model: str
    parsed: BaseModel | None = None  # filled when a schema was requested and valid
    input_tokens: int = 0
    output_tokens: int = 0          # visible answer tokens
    thinking_tokens: int = 0        # hidden reasoning tokens (billed as output)
    latency_ms: float = 0.0
    cost_usd: float = 0.0
    attempts: int = 1
    error: str | None = None        # e.g. schema validation problem

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens + self.thinking_tokens


class LLMError(Exception):
    """The call failed after all retries, or failed with a non-retryable error."""


class RetryableError(Exception):
    """Internal marker: this failure is temporary and worth another attempt."""


# --------------------------------------------------------------------------- #
# Pricing (kept in YAML so prices are config, not code)
# --------------------------------------------------------------------------- #
@dataclass
class ModelPrice:
    input_per_million: float = 0.0
    output_per_million: float = 0.0   # also applied to thinking tokens


def load_prices(path: str | Path = "config/models.yaml") -> dict[str, ModelPrice]:
    """Read per-model prices from config/models.yaml -> {model_id: ModelPrice}."""
    p = Path(path)
    if not p.exists():
        return {}
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    prices: dict[str, ModelPrice] = {}
    for tier in (data.get("tiers") or {}).values():
        prices[tier["model"]] = ModelPrice(
            float(tier.get("input_per_million_usd", 0.0)),
            float(tier.get("output_per_million_usd", 0.0)),
        )
    return prices


def estimate_cost(price: ModelPrice | None, input_tokens: int, output_tokens: int,
                  thinking_tokens: int = 0) -> float:
    """Cost in US dollars. Returns 0.0 if we have no price for the model."""
    if price is None:
        return 0.0
    return (input_tokens * price.input_per_million
            + (output_tokens + thinking_tokens) * price.output_per_million) / 1_000_000


# --------------------------------------------------------------------------- #
# Retry with exponential backoff + jitter
# --------------------------------------------------------------------------- #
def with_retries(call: Callable[[], Any], *, max_attempts: int = 4, base_delay_s: float = 1.0,
                 max_delay_s: float = 30.0, sleep: Callable[[float], None] = time.sleep) -> tuple[Any, int]:
    """Run `call()`; on RetryableError wait 1s, 2s, 4s ... (+ random jitter) and try again.

    Returns (result, attempts_used). `sleep` is a parameter so tests can pass a
    fake and finish instantly.
    """
    for attempt in range(1, max_attempts + 1):
        try:
            return call(), attempt
        except RetryableError as exc:
            if attempt == max_attempts:
                raise LLMError(f"gave up after {attempt} attempts: {exc}") from exc
            delay = min(max_delay_s, base_delay_s * 2 ** (attempt - 1))
            delay += random.uniform(0, delay * 0.25)       # jitter: avoid thundering herd
            log.warning(json.dumps({"event": "llm_retry", "attempt": attempt,
                                    "sleep_s": round(delay, 2), "reason": str(exc)[:200]}))
            sleep(delay)
    raise AssertionError("unreachable")


# --------------------------------------------------------------------------- #
# The Gemini client
# --------------------------------------------------------------------------- #
@dataclass
class GeminiClient:
    """Thin, testable wrapper around `google.genai.Client`.

    Parameters you will touch most:
      timeout_s       hard limit for one HTTP request
      max_attempts    total tries including the first (1 = no retry)
      min_interval_s  minimum gap between calls; protects the free-tier RPM limit
    """

    api_key: str | None = None
    # default_factory reads the env var when the object is created (after load_dotenv),
    # not when this module is imported.
    timeout_s: float = field(default_factory=lambda: float(os.getenv("LLM_TIMEOUT_S", "30")))
    max_attempts: int = field(default_factory=lambda: int(os.getenv("LLM_MAX_ATTEMPTS", "4")))
    min_interval_s: float = field(default_factory=lambda: float(os.getenv("LLM_MIN_INTERVAL_S", "0")))
    prices: dict[str, ModelPrice] = field(default_factory=dict)
    sleep: Callable[[float], None] = time.sleep
    sdk_client: Any = None            # inject a fake in tests
    _last_call: float = 0.0

    def __post_init__(self) -> None:
        if self.sdk_client is None:
            from google import genai          # imported lazily so tests never need it
            from google.genai import types

            key = self.api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
            if not key:
                raise LLMError("No API key. Put GEMINI_API_KEY in your .env file.")
            self.sdk_client = genai.Client(
                api_key=key,
                http_options=types.HttpOptions(
                    timeout=int(self.timeout_s * 1000),               # SDK wants milliseconds
                    retry_options=types.HttpRetryOptions(attempts=1),  # we retry ourselves
                ),
            )

    # -- public API --------------------------------------------------------- #
    def generate(self, *, model: str, user: str, system: str | None = None,
                 schema: type[T] | None = None, temperature: float | None = None,
                 max_output_tokens: int | None = None, thinking_level: str | None = None,
                 log_context: dict | None = None) -> LLMResult:
        """Call the model once (with retries) and return an LLMResult.

        * `schema`: a Pydantic model -> the API is asked for JSON matching it and
          we validate the reply. A reply that does not validate is NOT an
          exception: it comes back with `parsed=None` and `error` set, because
          for an evaluation tool "the model broke the format" is a result to record.
        * `temperature=None` means "do not send it" and keep the model default.
          Gemini 3+ models recommend keeping the default (1.0).
        """
        config = self._build_config(system, schema, temperature, max_output_tokens, thinking_level)
        self._respect_rate_limit()

        start = time.perf_counter()
        response, attempts = with_retries(
            lambda: self._call_once(model, user, config),
            max_attempts=self.max_attempts, sleep=self.sleep,
        )
        latency_ms = (time.perf_counter() - start) * 1000

        result = self._to_result(response, model, latency_ms, attempts)
        if schema is not None:
            try:
                result.parsed = schema.model_validate_json(result.text)
            except ValidationError as exc:
                result.error = f"schema_validation: {exc.errors()[0]['msg']}"
        self._log(result, log_context or {})
        return result

    # -- internals ---------------------------------------------------------- #
    def _build_config(self, system, schema, temperature, max_output_tokens, thinking_level):
        cfg: dict[str, Any] = {}
        if system:
            cfg["system_instruction"] = system      # separate channel from user data
        if temperature is not None:
            cfg["temperature"] = temperature
        if max_output_tokens is not None:
            cfg["max_output_tokens"] = max_output_tokens
        if thinking_level:
            cfg["thinking_config"] = {"thinking_level": thinking_level}
        if schema is not None:
            cfg["response_mime_type"] = "application/json"
            cfg["response_json_schema"] = schema.model_json_schema()
        return cfg

    def _call_once(self, model: str, user: str, config: dict):
        try:
            return self.sdk_client.models.generate_content(model=model, contents=user, config=config)
        except Exception as exc:  # noqa: BLE001 - we classify below
            code = getattr(exc, "code", None)
            if code in RETRYABLE_STATUS or _is_timeout(exc):
                raise RetryableError(f"{type(exc).__name__} {code}: {exc}") from exc
            raise LLMError(f"{type(exc).__name__} {code}: {exc}") from exc

    def _respect_rate_limit(self) -> None:
        if self.min_interval_s <= 0:
            return
        wait = self.min_interval_s - (time.monotonic() - self._last_call)
        if wait > 0 and self._last_call:
            self.sleep(wait)
        self._last_call = time.monotonic()

    def _to_result(self, response, model: str, latency_ms: float, attempts: int) -> LLMResult:
        usage = getattr(response, "usage_metadata", None)
        inp = getattr(usage, "prompt_token_count", 0) or 0
        out = getattr(usage, "candidates_token_count", 0) or 0
        think = getattr(usage, "thoughts_token_count", 0) or 0
        text = getattr(response, "text", None) or ""
        return LLMResult(
            text=text, model=model, input_tokens=inp, output_tokens=out, thinking_tokens=think,
            latency_ms=round(latency_ms, 1), attempts=attempts,
            cost_usd=estimate_cost(self.prices.get(model), inp, out, think),
        )

    @staticmethod
    def _log(result: LLMResult, ctx: dict) -> None:
        # One JSON object per line = easy to grep, load into pandas, or ship to a log tool.
        log.info(json.dumps({
            "event": "llm_call", **ctx, "model": result.model,
            "latency_ms": result.latency_ms, "input_tokens": result.input_tokens,
            "output_tokens": result.output_tokens, "thinking_tokens": result.thinking_tokens,
            "cost_usd": round(result.cost_usd, 6), "attempts": result.attempts,
            "error": result.error,
        }))


def _is_timeout(exc: Exception) -> bool:
    name = type(exc).__name__.lower()
    return "timeout" in name or isinstance(exc, TimeoutError)


class LLM(Protocol):
    """What the application code depends on. GeminiClient and the fakes both fit."""

    def generate(self, *, model: str, user: str, system: str | None = None,
                 schema: type[BaseModel] | None = None, temperature: float | None = None,
                 max_output_tokens: int | None = None, thinking_level: str | None = None,
                 log_context: dict | None = None) -> LLMResult: ...


def setup_json_logging(level: str | None = None) -> None:
    """Print log records as they are (our messages are already JSON strings)."""
    logging.basicConfig(level=(level or os.getenv("LOG_LEVEL", "INFO")).upper(),
                        format="%(message)s")
