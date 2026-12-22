"""Tests for ai_core/llm_client.py using a fake SDK client (no network, no key)."""
import pytest
from pydantic import BaseModel

from ai_core.llm_client import GeminiClient, LLMError, ModelPrice, estimate_cost, with_retries, RetryableError
from ai_core.testing import FakeAPIError, FakeSDKClient, FakeSDKResponse


class Answer(BaseModel):
    label: str


def make_client(script, **kw):
    sleeps = []
    client = GeminiClient(sdk_client=FakeSDKClient(script), sleep=sleeps.append,
                          max_attempts=kw.pop("max_attempts", 4), min_interval_s=0, **kw)
    return client, sleeps


def test_success_maps_usage_and_cost():
    prices = {"m": ModelPrice(input_per_million=1.0, output_per_million=10.0)}
    client, _ = make_client([FakeSDKResponse("hi", 1000, 100, 50)], prices=prices)
    r = client.generate(model="m", user="hello")
    assert r.text == "hi"
    assert (r.input_tokens, r.output_tokens, r.thinking_tokens) == (1000, 100, 50)
    # 1000*1/1e6 + (100+50)*10/1e6 = 0.001 + 0.0015
    assert r.cost_usd == pytest.approx(0.0025)
    assert r.attempts == 1


def test_retries_on_429_then_succeeds():
    client, sleeps = make_client([FakeAPIError(429), FakeAPIError(503), FakeSDKResponse("ok")])
    r = client.generate(model="m", user="x")
    assert r.text == "ok" and r.attempts == 3
    assert len(sleeps) == 2 and sleeps[1] > sleeps[0]          # exponential backoff


def test_does_not_retry_bad_request():
    client, sleeps = make_client([FakeAPIError(400), FakeSDKResponse("never")])
    with pytest.raises(LLMError):
        client.generate(model="m", user="x")
    assert sleeps == []


def test_gives_up_after_max_attempts():
    client, sleeps = make_client([FakeAPIError(429)] * 3, max_attempts=3)
    with pytest.raises(LLMError, match="gave up after 3"):
        client.generate(model="m", user="x")
    assert len(sleeps) == 2


def test_structured_output_valid_and_invalid():
    client, _ = make_client([FakeSDKResponse('{"label": "a"}'), FakeSDKResponse('{"oops": 1}')])
    good = client.generate(model="m", user="x", schema=Answer)
    bad = client.generate(model="m", user="x", schema=Answer)
    assert good.parsed == Answer(label="a") and good.error is None
    assert bad.parsed is None and bad.error.startswith("schema_validation")


def test_config_sent_to_sdk():
    client, _ = make_client([FakeSDKResponse('{"label": "a"}')])
    client.generate(model="m", user="data", system="rules", schema=Answer)
    cfg = client.sdk_client.calls[0]["config"]
    assert cfg["system_instruction"] == "rules"
    assert cfg["response_mime_type"] == "application/json"
    assert cfg["response_json_schema"]["properties"]["label"]["type"] == "string"
    assert "temperature" not in cfg          # None means "keep the model default"


def test_with_retries_jitter_is_bounded():
    sleeps = []
    calls = iter([RetryableError("a"), RetryableError("b"), "done"])

    def call():
        item = next(calls)
        if isinstance(item, Exception):
            raise item
        return item

    result, attempts = with_retries(call, base_delay_s=1.0, sleep=sleeps.append)
    assert result == "done" and attempts == 3
    assert 1.0 <= sleeps[0] <= 1.25 and 2.0 <= sleeps[1] <= 2.5


def test_estimate_cost_without_price_is_zero():
    assert estimate_cost(None, 10, 10) == 0.0
