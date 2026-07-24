# Patient Registration Voice AI Agent

## Architecture
```
Phone Call (Caller) <-> Vapi (Telephony + STT/TTS + LLM) <-> FastAPI Backend (this repo) <-> SQLite
                                                                      |
                                                                      v
                                                              REST API (also used by reviewers)
```

- **Telephony + Voice AI**: Vapi (handles phone number provisioning, STT,
  TTS, turn-taking, and LLM orchestration via function calling).
- **LLM**: configured inside Vapi (GPT-4o / Claude, see Vapi dashboard).
- **Backend**: Python FastAPI, exposes REST CRUD API for patients.
- **Database**: SQLite (`patients.db`), file-based, persists across restarts.

## Why this stack
- SQLite over Postgres: zero setup, persists to disk, plenty for this scale
  and time constraint. Trade-off: not ideal for concurrent writes at scale.
- Vapi over raw Twilio+Whisper+ElevenLabs: abstracts STT/TTS/turn-taking so
  the challenge's actual focus areas (prompt design, backend integration,
  data modeling) get the available time instead of audio pipeline glue code.
- FastAPI over Flask/Express: built-in Pydantic validation matches the
  strict field-validation requirements directly or a lot of it.

## Setup
```bash
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
API available at `http://localhost:8000`. SQLite file (`patients.db`)
created automatically on first run.

## Expose locally with ngrok (for Vapi to reach your webhook)
```bash
ngrok http 8000
```
Copy the `https://...ngrok-free.app` URL into `VAPI_CONFIG.md` function
definitions as `BACKEND_URL`, then paste those into your Vapi assistant.

## Deploying (optional, for a persistent public URL)
Railway/Render: push this repo, set start command to
`uvicorn app.main:app --host 0.0.0.0 --port $PORT`.

## API Endpoints
| Method | Endpoint | Description |
|---|---|---|
| GET | /patients | List patients (filters: last_name, date_of_birth, phone_number) |
| GET | /patients/:id | Get one patient |
| POST | /patients | Create patient |
| PUT | /patients/:id | Partial update |
| DELETE | /patients/:id | Soft delete (sets deleted_at) |
| GET | /patients/lookup/by-phone/:phone | Duplicate-detection helper for the voice agent |
| GET | /health | Health check |

All responses: `{ "data": ..., "error": null }`.

## Voice Agent Prompt & Tools
See `VAPI_CONFIG.md` for the full system prompt and function-calling
definitions used to connect Vapi's assistant to this backend.

## Known Limitations / Trade-offs
- SQLite is single-file, fine for demo/review but not for concurrent
  production load — would move to Postgres for that.
- No auth on the REST API — acceptable for this assessment's scope, would
  add API-key or OAuth in production.
- Call transcripts aren't persisted to the DB (only final data payload is
  logged to stdout) — noted as a "Next Steps" bonus item, not implemented
  due to time constraint.
- Duplicate detection matches on exact phone number only (no fuzzy name
  matching).

## Next Steps (if more time were available)
- Persist full call transcripts linked to patient_id.
- Add automated tests for the API layer.
- Add a simple dashboard UI listing registered patients.
- Multi-language support via Vapi's language detection + prompt switching.
