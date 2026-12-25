class LLMError(Exception):
    """Raised when an LLM request fails."""

from dataclasses import dataclass
from pydantic import BaseModel

@dataclass

class LLMResult:
    """Everything we want to know about one model call."""
    text: str
    model: str
    parsed: BaseModel | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    latency_ms: float = 0.0
    cost_usd: float = 0.0
    attempts: int = 1
    error: str | None = None

