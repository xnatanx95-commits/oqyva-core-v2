# OQYVA CORE V2 — AI provider-connected backend

## Architecture
OQYVA app -> OQYVA CORE API -> provider adapter -> AI model.
The model API key stays on the backend and must never be placed in frontend code.

## Required Render environment variables
In the OQYVA CORE backend service, add these environment variables in Render:

- `OQYVA_PROVIDER=openai`
- `OPENROUTER_API_KEY=your_private_openrouter_key`
- `OQYVA_MODEL=openrouter/free` (or another model available to your OpenRouter account)

Create an API key in your OpenRouter account and paste it only into Render's secret environment-variable field. Never put the key in GitHub, frontend code, or this chat.

The code now defaults to the live OpenRouter-backed provider. It will return a clear server error if the key is missing instead of silently answering in mock/demo mode. To intentionally use the demo provider for local testing, set `OQYVA_PROVIDER=mock`.

## Run locally
Python 3.10+ recommended.

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## API
- `GET /health`
- `POST /v1/core`

Example request:
```json
{
  "user_id": "demo-user",
  "message": "Help me plan a short video about a blue sports car",
  "remember": false,
  "language": "en"
}
```

## Important limitations before production
The live provider requires a valid OpenRouter API key and a model available to your account. Model availability, speed, and pricing depend on the selected model and provider conditions.

Before public launch add: authentication, authorization, rate limiting, usage metering, budget caps, retries/timeouts, logging without sensitive data, user memory controls/deletion, encryption, privacy terms, abuse prevention and tests.
