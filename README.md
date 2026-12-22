# LLM Gateway

One API that every LLM request goes through. It will handle provider failover, rate limits, team budgets, cost tracking and routing to cheaper models.

> **Work in progress.** The chat endpoint and Gemini provider are working. More features are being added.

## Tech stack

Python · FastAPI · httpx · pytest · Ruff · GitHub Actions

## Run it locally

```bash
git clone https://github.com/makhtar607/LLM-Gateway.git
cd LLM-Gateway
python -m venv .venv
# Windows: .venv\Scripts\activate   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and add your Gemini API key, then:

```bash
python -m uvicorn app.main:app --reload
```

Open http://localhost:8000/docs to try the API.

## Tests

```bash
python -m pytest
```

## Roadmap

- [x] Health endpoint, tests, CI
- [x] Chat endpoint with Gemini
- [ ] More providers + automatic failover
- [ ] Rate limiting and team budgets
- [ ] Cost tracking and metrics
- [ ] Smart routing to cheaper models
