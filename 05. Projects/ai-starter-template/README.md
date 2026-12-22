# AI project starter template (Module 0)

Copy this folder to start each project in the guide.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # paste your GEMINI_API_KEY from https://aistudio.google.com/apikey
pytest                        # offline tests, no key needed
python main.py "The delivery was fast and the food was hot!"
```

- `ai_core/llm_client.py`  GeminiClient: timeout, retry with backoff, JSON-schema output, tokens, latency, cost, JSON logs
- `ai_core/prompt_loader.py`  prompts as versioned YAML with {{placeholders}}
- `ai_core/security.py`  delimiting untrusted text, injection hints, PII scrubbing, safe fallback
- `ai_core/testing.py`  FakeLLM / FakeSDKClient for free, instant tests
