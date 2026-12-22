"""Starter entry point: load a prompt, call Gemini with a schema, print the result.

    python main.py "The delivery was fast and the food was hot!"
"""
import sys
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel

from ai_core.llm_client import GeminiClient, ModelPrice, setup_json_logging
from ai_core.prompt_loader import load_prompt
from ai_core.security import scrub_pii

MODEL = "gemini-3.5-flash-lite"   # VERIFY at https://ai.google.dev/gemini-api/docs/models
PRICE = ModelPrice(input_per_million=0.30, output_per_million=2.50)  # VERIFY on the pricing page


class Sentiment(BaseModel):
    sentiment: Literal["positive", "neutral", "negative", "mixed"]
    confidence: float


def main() -> None:
    load_dotenv()
    setup_json_logging("INFO")
    text, pii = scrub_pii(" ".join(sys.argv[1:]) or "The rider was late but polite.")
    system, user = load_prompt("prompts/example/v1.yaml").render(text=text)
    result = GeminiClient(prices={MODEL: PRICE}).generate(
        model=MODEL, system=system, user=user, schema=Sentiment)
    print(result.parsed or f"invalid output: {result.error}\n{result.text}", "| PII removed:", pii)


if __name__ == "__main__":
    main()
