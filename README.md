## Shubham Motors AI Voice Agent

Production-ready AI voice calling backend for Exotel + Sarvam + Gemini.

## What changed for production

- Removed Groq runtime dependency from live call flow.
- Added admin security via `ADMIN_API_TOKEN`.
- Added optional webhook verification via `EXOTEL_WEBHOOK_TOKEN`.
- Added safe upload filename handling + file size limits.
- Added complete-sentence response guard to avoid broken output.
- Added evolving local knowledge brain backed by SQLite (`data/brain.db`).
- Added hybrid router: intent/FAQ/offers first, LLM fallback only when needed.
- Added per-call AI budget controls for token reduction.
- Added startup config warnings and knowledge store initialization.

## Required environment variables

- `EXOTEL_API_KEY`
- `EXOTEL_API_TOKEN`
- `EXOTEL_ACCOUNT_SID`
- `EXOTEL_PHONE_NUMBER`
- `EXOTEL_SUBDOMAIN`
- `EXOTEL_APP_ID`
- `SARVAM_API_KEY`
- `GEMINI_API_KEY`
- `ADMIN_API_TOKEN`
- `PUBLIC_URL`

Optional:

- `EXOTEL_WEBHOOK_TOKEN`
- `DEEPGRAM_API_KEY`
- `MAX_UPLOAD_MB` (default 8)
- `THREAD_POOL_SIZE` (default 16)
- `STT_TIMEOUT_SEC` (default 6.0)
- `LLM_TIMEOUT_SEC` (default 5.0)
- `TTS_TIMEOUT_SEC` (default 5.0)
- `RECORDING_DOWNLOAD_TIMEOUT` (default 6.0)
- `MAX_LLM_TURNS_PER_CALL` (default 2)
- `MAX_AI_TURNS_PER_CALL` (default 3)

## Run locally

```bash
pip install -r requirements.txt
python main.py
```

## Dashboard access

Open with token:

`https://<your-domain>/dashboard?admin_token=<ADMIN_API_TOKEN>`

The dashboard sends this token to protected write APIs.

## AWS deployment recommendation

For your current scale (`<50 calls/day`), deploy using:

- `EC2 + Docker + systemd` (fastest and cheapest reliable setup)
- One app instance (to avoid duplicate scheduler jobs)

## Latency and cost notes

- Fast path: intent match + phrase cache avoids full LLM/TTS roundtrips.
- Hybrid KB router serves FAQ/offer answers without LLM tokens.
- Short sentence policy reduces TTS and token latency.
- Keep per-turn response to 1-2 short sentences for lower call duration and cost.

## Brain learning import

Import existing local call logs into the learning brain:

- Endpoint: `POST /api/brain/rebuild`
- Header: `x-admin-token: <ADMIN_API_TOKEN>`

## Hybrid metrics and barge-in

- Hybrid metrics endpoint: `POST /api/metrics/hybrid`
- Header: `x-admin-token: <ADMIN_API_TOKEN>`
- Returns counters:
  - `intent_hits`, `faq_hits`, `offer_hits`, `llm_calls`, `human_handoffs`, `barge_in_events`

Real-time voice interruption handling is enabled in websocket flow:
- If customer speaks while AI audio is playing, app cuts playback and listens.
- Configure sensitivity with `BARGE_IN_MIN_BYTES` (default `4000`).

## Security checklist before go-live

- Set strong `ADMIN_API_TOKEN`.
- Set `EXOTEL_WEBHOOK_TOKEN` and configure same header from your webhook gateway.
- Put app behind HTTPS reverse proxy.
- Restrict public access to dashboard URL.
