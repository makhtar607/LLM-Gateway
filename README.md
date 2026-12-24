# LLM Gateway

One API that every LLM request goes through. It keeps apps working when a provider fails, and will add rate limits, team budgets, cost tracking and routing to cheaper models.

> **Work in progress.** Chat, multi-provider failover and circuit breakers are working. More features are being added.

## Features so far

- **OpenAI-compatible endpoint:** `POST /v1/chat/completions`
- **Multiple providers:** Gemini and OpenRouter behind one interface
- **Retries with exponential backoff** for temporary errors (429, 5xx, timeouts)
- **Automatic failover** to the next provider when one fails
- **Circuit breaker:** skips a provider that keeps failing, then tests it again after a cooldown
- **Clear errors:** 502 (provider error), 503 (all providers unavailable), 504 (timeout)

## Tech stack

Python · FastAPI · httpx · Pydantic · pytest · Ruff · Pyright · GitHub Actions · Docker

## Run it locally

```bash
git clone https://github.com/makhtar607/LLM-Gateway.git
cd LLM-Gateway
python -m venv .venv
# Windows: .venv\Scripts\activate   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and add at least one provider key (Gemini or OpenRouter), then:

```bash
python -m uvicorn app.main:app --reload
```

Open http://localhost:8000/docs to try the API.

## Tests and checks

```bash
ruff check .
pyright
python -m pytest
```

CI runs all three on every pull request.

## Roadmap

- [x] Health endpoint, tests, CI
- [x] Chat endpoint with Gemini
- [x] Provider interface + OpenRouter
- [x] Retries, backoff and failover
- [x] Circuit breaker
- [x] Type checking in CI
- [x] Rate limiting (Redis)
- [ ] Team budgets and cost tracking
- [ ] Caching and metrics
- [ ] Smart routing to cheaper models
