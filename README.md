# OQYVA CORE V2

OQYVA is a chat-first AI product. The frontend calls this FastAPI service, which routes requests to the configured model provider.

## Current architecture
OQYVA frontend -> OQYVA CORE API -> provider adapter -> model provider.

The model API key stays on the backend and must never be placed in frontend code.

## Render environment variables
Set these on the OQYVA CORE backend service:

- `OQYVA_PROVIDER=openai`
- `OPENROUTER_API_KEY=<private key>`
- `OQYVA_MODEL=openrouter/free`
- Optional: `OQYVA_REQUEST_TIMEOUT=45`
- Optional: `OQYVA_MAX_RETRIES=1`
- Optional: `OQYVA_MAX_RESPONSE_TOKENS=1200`

Never put API keys in GitHub, frontend code, or chat messages. Model availability, speed, and pricing depend on the selected provider and model. A free model can be slower or temporarily unavailable.

## Run locally
Python 3.10+ recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## API
- `GET /health`
- `POST /v1/core`
- `POST /v1/transcribe` (uses a paid-capable provider endpoint; the frontend voice flow currently does not depend on it)

Example request:

```json
{
  "user_id": "demo-user",
  "message": "Help me plan a short video",
  "remember": false,
  "language": "en"
}
```

## Product roadmap — five parallel tracks

1. **Intelligence and speed** — improve answer quality, provider reliability, latency, and cost controls.
2. **Multilingual experience** — keep interface and model language behavior consistent across supported languages; voice requires a reliable speech stack.
3. **Capabilities** — add real, permissioned tools for web research, files, and media generation. Never show a capability as active until it is connected and tested.
4. **Product experience** — improve chat usability, accessibility, loading/error states, and mobile performance without unnecessary UI complexity.
5. **Growth and monetization** — prepare accounts, usage limits, plans, analytics, and payments only after privacy, security, and adult-owned billing setup are ready.

## Production blockers — not yet implemented
Before public launch, OQYVA still needs authentication and authorization, persistent user data with deletion controls, rate limiting, usage metering and budget caps, privacy terms, abuse prevention, monitoring, automated tests, and a verified billing provider. Do not treat this repository as production-ready yet.


## Provider switching

The backend supports these provider modes through `OQYVA_PROVIDER`:

- `openai` (default) or `openrouter`: existing OpenRouter adapter; set `OPENROUTER_API_KEY` and `OQYVA_MODEL`.
- `compatible`: any OpenAI-compatible chat-completions endpoint; set `OQYVA_BASE_URL`, `OQYVA_API_KEY`, and `OQYVA_MODEL`.
- `mock`: local demo response; no model inference.

For example, a compatible endpoint can be configured on the backend service without changing frontend code. Keep all API keys in backend environment variables. A browser-local model such as WebLLM is not automatically an API endpoint; it needs a separate client-side integration and cannot serve other users from one iPad.
