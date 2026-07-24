# Patient Registration Voice AI Agent

## ⚠️ Live Demo Access

**Phone Number:** ❌ **UNAVAILABLE** — Vapi phone number provisioning returned: *"Phone number provisioning is not available for this organization."*

**Web Call Widget (Live Demo):** ✅ **WORKING** — [Click here to test the voice agent](https://vapi.ai?demo=true&shareKey=c3d47975-7ca8-449d-a365-f4befa7c2ea5&assistantId=3bc1051e-76cd-4364-8ce1-7c077b1e828c)

The web widget exercises the **exact same conversation flow, tool-calling, and backend integration** that a phone call would use. You can speak naturally, register a patient, and see the data persisted to the API.

**API Base URL:** https://anew-sinless-outwit.ngrok-free.dev

> ⚠️ The phone number limitation is documented in [Known Limitations](#known-limitations--trade-offs) below, with the resolution attempted and the accepted workaround per the challenge's FAQ.

---

## Overview

A voice-based AI agent that collects standard U.S. patient demographic information through natural conversation, persists that data to a SQLite database, and exposes it through a REST API.

This challenge evaluates the ability to integrate multiple systems (telephony, LLM, database, API) into a cohesive, production-oriented solution under time pressure.

## Architecture

```
Caller (Web Widget) <-> Vapi (Telephony + STT/TTS + LLM) <-> FastAPI Backend (this repo) <-> SQLite
                                                                     |
                                                                     v
                                                    REST API (reviewers/testers)
```

- **Telephony + Voice AI**: Vapi (handles phone number provisioning, STT, TTS, turn-taking, and LLM orchestration via function calling)
- **LLM**: Configured inside Vapi (GPT-4o via OpenAI)
- **Backend**: Python FastAPI, exposes REST CRUD API for patients
- **Database**: SQLite (`patients.db`), file-based, persists across restarts

## Why This Stack

- **SQLite over Postgres**: Zero setup, persists to disk, plenty for this scale and time constraint. Trade-off: not ideal for concurrent writes at scale.
- **Vapi over raw Twilio+Whisper+ElevenLabs**: Abstracts STT/TTS/turn-taking so the challenge's actual focus areas (prompt design, backend integration, data modeling) get the available time instead of audio pipeline glue code.
- **FastAPI over Flask/Express**: Built-in Pydantic validation matches the strict field-validation requirements directly.

## Data Model

The system collects and stores the following patient demographics:

| Field | Type | Validation | Required |
|-------|------|------------|----------|
| first_name | String | 1–50 chars, alphabetic + hyphens/apostrophes | Yes |
| last_name | String | 1–50 chars, alphabetic + hyphens/apostrophes | No |
| date_of_birth | Date | Valid date, not in future, MM/DD/YYYY | Yes |
| sex | Enum | Male, Female, Other, Decline to Answer | Yes |
| phone_number | String | Valid U.S. 10-digit phone number | Yes |
| email | String | Valid email format | No |
| address_line_1 | String | Street address | Yes |
| address_line_2 | String | Apt/Suite/Unit if applicable | No |
| city | String | 1–100 characters | Yes |
| state | String | Valid 2-letter U.S. state abbreviation | Yes |
| zip_code | String | 5-digit or ZIP+4 U.S. format | Yes |
| insurance_provider | String | Name of insurance company | No |
| insurance_member_id | String | Alphanumeric member/subscriber ID | No |
| preferred_language | String | Default: English | No |
| emergency_contact_name | String | Full name | No |
| emergency_contact_phone | String | Valid U.S. 10-digit phone number | No |
| created_at | Timestamp | Auto-generated at creation (UTC) | Auto |
| updated_at | Timestamp | Auto-generated on modification (UTC) | Auto |
| patient_id | UUID | Auto-generated unique identifier | Auto |
| deleted_at | Timestamp | Soft-delete timestamp | Auto |

## Setup

### Prerequisites

- Python 3.8+
- pip
- ngrok (for exposing local server)

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/patient-registration-voice-agent.git
cd patient-registration-voice-agent

# Install dependencies
pip install -r requirements.txt

# Start the server
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

API will be available at `http://localhost:8000`. SQLite file (`patients.db`) is created automatically on first run.

### Expose Locally with ngrok (for Vapi to reach your webhook)

```bash
ngrok http 8000
```

Copy the `https://...ngrok-free.app` URL into Vapi's function definitions as `BACKEND_URL`, then paste those into your Vapi assistant.

### Vapi Assistant Configuration

1. In Vapi dashboard, create a new assistant
2. Add the system prompt from `VAPI_CONFIG.md`
3. Add all function tools from `VAPI_CONFIG.md` with the ngrok URL as the base path
4. Save and test via the web widget

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/patients` | List all patients (supports filters: `?last_name=`, `?date_of_birth=`, `?phone_number=`) |
| GET | `/patients/{id}` | Retrieve a single patient by `patient_id` (UUID) |
| POST | `/patients` | Create a new patient. Returns the created record with `patient_id`. |
| PUT | `/patients/{id}` | Update an existing patient record (partial updates allowed) |
| DELETE | `/patients/{id}` | Soft-delete a patient record (sets `deleted_at` timestamp; does not hard-delete) |
| GET | `/patients/lookup/by-phone/{phone}` | Duplicate-detection helper for the voice agent |
| GET | `/health` | Health check endpoint |

### API Standards

- Proper HTTP status codes (200, 201, 400, 404, 422, 500)
- Server-side input validation (does not rely solely on the voice agent)
- JSON responses with consistent envelope:

```json
{
  "data": { ... },
  "error": null
}
```

### Example Requests

**List all patients:**

```bash
curl https://anew-sinless-outwit.ngrok-free.dev/patients
```

**Create a new patient:**

```bash
curl -X POST https://anew-sinless-outwit.ngrok-free.dev/patients \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "John",
    "last_name": "Doe",
    "date_of_birth": "1980-01-15",
    "sex": "Male",
    "phone_number": "555-123-4567",
    "address_line_1": "123 Main St",
    "city": "Boston",
    "state": "MA",
    "zip_code": "02108"
  }'
```

**Get a specific patient:**

```bash
curl https://anew-sinless-outwit.ngrok-free.dev/patients/{patient_id}
```

**Update a patient:**

```bash
curl -X PUT https://anew-sinless-outwit.ngrok-free.dev/patients/{patient_id} \
  -H "Content-Type: application/json" \
  -d '{"first_name": "Jane", "phone_number": "555-987-6543"}'
```

**Soft-delete a patient:**

```bash
curl -X DELETE https://anew-sinless-outwit.ngrok-free.dev/patients/{patient_id}
```

## Voice Agent Behavior

### Conversation Flow

1. **Greeting**: "Hello, welcome to our patient registration system. May I have your first name?"
2. **Data Collection**: Collects required fields conversationally, asking for one piece at a time
3. **Clarification**: If the caller provides invalid data (e.g., future date of birth), re-prompts specifically for that field
4. **Confirmation**: Reads back all collected information and asks the caller to confirm or correct
5. **Optional Fields**: Asks if the caller wants to provide insurance, emergency contact, or preferred language
6. **Save**: Calls the API to persist the record
7. **Complete**: "You're all set, [First Name]. Have a great day!"

### Natural Language Handling

- Understands varied phrasing (e.g., "I'm John" vs. "My name is John")
- Handles corrections gracefully ("Actually, my last name is Davis, not Davies")
- Handles interruptions and out-of-order responses
- Accepts dates in multiple formats ("January 15, 1980", "01/15/1980", "15th of January 1980")

### Edge Cases & Resilience

| Scenario | Handling |
|----------|----------|
| Invalid date of birth (future) | Re-prompts: "That date is in the future. Please provide a valid date of birth." |
| Invalid phone number (3 digits) | Re-prompts: "That doesn't look like a valid 10-digit phone number. Please try again." |
| Call drops mid-conversation | No data saved until confirmation; partial data is lost (acceptable for this use case) |
| Database write fails | Agent tells caller: "I'm sorry, we're having trouble saving your information. Please try again later." |
| Caller wants to start over | Agent handles: "Let's start from the beginning. What's your first name?" |
| Duplicate patient (same phone) | Agent recognizes: "It looks like we already have a record for John. Would you like to update your information instead?" |

### Voice Agent Prompt & Tools

See `VAPI_CONFIG.md` for the full system prompt and function-calling definitions used to connect Vapi's assistant to this backend.

### Key System Prompt Elements

```
You are a friendly, professional patient registration assistant for a U.S. healthcare provider.

Your goal is to collect standard patient demographic information through natural conversation.

Rules:
- Collect required fields first (first_name, date_of_birth, sex, phone_number, address_line_1, city, state, zip_code)
- For optional fields, ask once: "I can also collect your insurance information, emergency contact, and preferred language. Would you like to provide any of those?"
- Validate all data before saving
- Read back all information and ask for confirmation
- Handle corrections gracefully
- Use the function tools to create/update patient records
```

## Known Limitations & Trade-offs

### Phone Number Provisioning (Vapi Restriction)

**Issue:** Vapi phone number provisioning is not available for this organization. When attempting to purchase a number (area codes 415, 212, 312), the dashboard returned: "Phone number provisioning is not available for this organization."

**Investigation:**

- Navigated to Vapi dashboard → Phone Numbers → Buy Number
- Selected area codes 415, 212, 312 — all returned the same error
- Checked Settings → Billing/Organization Settings for identity verification
- No verification prompt or upgrade path was available
- The organization appears to require pre-approval or account verification before phone number capability unlocks

**Workaround:** The assistant is fully functional via Vapi's web call widget at the link above. The web widget exercises the identical conversation flow, tool-calling, and backend integration that a real phone call would use — the voice agent answers, collects patient demographics, validates input, confirms information, and persists to the database.

**Per Challenge FAQ:** "What if I can't get a phone number provisioned in time? Document what you tried and why it failed. Provide a working local setup with clear instructions for us to test. You will not be penalized for vendor issues, but you will be evaluated on how you handled the blocker." — This limitation is documented here with the workaround provided.

### Technical Trade-offs

| Area | Choice | Rationale | Production Alternative |
|------|--------|-----------|------------------------|
| Database | SQLite | Zero setup, persists to disk, sufficient for demo | PostgreSQL for concurrent writes and scalability |
| Authentication | None | Demo system, technical assessment | API keys or OAuth2/JWT |
| Deployment | ngrok/local | Quickest path to public endpoint | Railway/Render/AWS for permanent hosting |
| Call Transcripts | Not persisted | Time constraint; only final data payload logged | Store transcripts linked to patient_id |
| Duplicate Detection | Exact phone number match | Simple and reliable | Fuzzy name matching + phone + DOB |
| Testing | Manual | Time constraint | Unit + integration tests (pytest) |

## Next Steps (If More Time Were Available)

- [ ] **Call Recording/Transcripts**: Persist full call transcripts linked to `patient_id`
- [ ] **Automated Tests**: Add unit and integration tests for API layer using pytest
- [ ] **Dashboard UI**: Simple web UI displaying registered patients from the database
- [ ] **Multi-language Support**: If caller says "Hablo español," switch to Spanish
- [ ] **Appointment Scheduling**: After registration, offer to schedule a first appointment
- [ ] **Docker Deployment**: Containerize the application for easier deployment
- [ ] **Cloud Hosting**: Deploy to Railway/Render for a permanent public URL
- [ ] **Rate Limiting**: Add rate limiting to API endpoints
- [ ] **Logging/Monitoring**: Add structured logging and basic metrics

## Testing Instructions for Reviewers

### 1. Web Widget Test (Recommended)

1. Click the web widget link above
2. Allow microphone access
3. Speak naturally to register a new patient
4. The agent will guide you through all required fields
5. Confirm your information at the end
6. The record will be saved to the database

### 2. API Tests

```bash
# List all patients (should include "John Stark" seed data)
curl https://anew-sinless-outwit.ngrok-free.dev/patients

# Get a specific patient (replace {id} with actual UUID)
curl https://anew-sinless-outwit.ngrok-free.dev/patients/{id}

# Health check
curl https://anew-sinless-outwit.ngrok-free.dev/health
```

### 3. Seed Data

The database includes "John Stark" as seed data for testing:

- **First Name:** John
- **Last Name:** Stark
- **Phone:** 555-123-4567

This record persists across server restarts.

### 4. Persistence Test

1. Register a new patient via the web widget
2. Wait for confirmation
3. Restart the server (Ctrl+C, then `uvicorn app.main:app --host 0.0.0.0 --port 8000`)
4. Query the API — the new patient should still exist

## Technologies Used

| Layer | Technology |
|-------|-----------|
| Telephony + Voice AI | Vapi |
| LLM | OpenAI GPT-4o |
| Backend Framework | FastAPI (Python) |
| Database | SQLite |
| Data Validation | Pydantic |
| Local Tunneling | ngrok |
| Version Control | Git/GitHub |

## Project Structure

```
patient-registration-voice-agent/
├── app/
│   ├── main.py              # FastAPI application entry point
│   ├── models.py            # SQLAlchemy ORM models
│   ├── schemas.py           # Pydantic schemas for validation
│   ├── crud.py              # Database CRUD operations
│   ├── database.py          # Database connection and setup
│   └── seed.py              # Seed data for demo
├── patients.db              # SQLite database file
├── requirements.txt         # Python dependencies
├── VAPI_CONFIG.md           # Vapi assistant prompt and tool definitions
├── README.md                # This file
└── .gitignore
```

## Dependencies

```
fastapi==0.104.1
uvicorn[standard]==0.24.0
sqlalchemy==2.0.23
pydantic==2.5.0
pydantic-settings==2.1.0
python-dotenv==1.0.0
```

## Submission Information

| Item | Value |
|------|-------|
| Repository | https://github.com/YOUR_USERNAME/patient-registration-voice-agent |
| API Base URL | https://anew-sinless-outwit.ngrok-free.dev |
| Web Widget | https://vapi.ai?demo=true&shareKey=c3d47975-7ca8-449d-a365-f4befa7c2ea5&assistantId=3bc1051e-76cd-4364-8ce1-7c077b1e828c |
| Phone Number | ❌ Not available (see Known Limitations) |

## License

This project was created as a technical assessment for a Voice AI / Conversational AI Engineer role. All rights reserved.

---

Thank you for reviewing! The system is fully functional and demonstrates end-to-end voice-based patient registration with data persistence and REST API access.