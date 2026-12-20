# OQYVA CORE V2 — Provider-connected prototype

## Architecture
OQYVA app -> OQYVA CORE API -> provider adapter -> AI model
The mobile app never receives the model API key. Only the backend stores it.

## Run locally
Python 3.10+ recommended.

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set:
- `OQYVA_PROVIDER=openai`
- `OPENAI_API_KEY=...` (keep secret; do not paste it into chat or the mobile app)
- `OQYVA_MODEL=gpt-4.1-mini` (change to a model available to your API account)

Load environment variables before running the server. For example, install `python-dotenv` and call `load_dotenv()` at startup, or set them in your hosting provider's secret manager.

Start:
```bash
uvicorn app.main:app --reload
```

API:
- `GET /health`
- `POST /v1/core`

Example request:
```json
{
  "user_id": "demo-user",
  "message": "Help me plan a short video about a blue sports car",
  "remember": false
}
```

## Connecting the mobile app later
The app sends HTTPS requests to your deployed OQYVA CORE server at `/v1/core`.
The server calls the selected provider and returns JSON. The app displays `response`.
For production, add verified login and derive user_id from the authenticated session; do not trust a user_id supplied by the phone.

## Switch to OQYVA's own model later
Implement another adapter in `app/providers/` with the same `generate()` method, then select it in `get_provider()`. The app's API contract can stay the same.

## Important limitations before production
This is a real API integration structure, but it is not deployed or connected to an API key yet. The default provider is a mock to avoid unexpected charges. The OpenAI adapter uses the Responses API. The model name is configurable and must be available to your account.

Before public launch add: authentication, authorization, rate limiting, usage metering, budget caps, retries/timeouts, logging without sensitive data, user memory controls/deletion, encryption, privacy terms, abuse prevention and tests.
