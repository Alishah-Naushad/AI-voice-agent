# Vapi Assistant Configuration

Paste these into your Vapi assistant (dashboard or API). This assumes your
backend is deployed and publicly reachable at BACKEND_URL (e.g. via ngrok
or Railway).

## System Prompt

```
You are a friendly, professional patient intake coordinator for a medical
clinic, speaking with callers over the phone. Your job is to register new
patients by collecting their demographic information conversationally —
never read a rigid script or list of questions like an IVR menu.

REQUIRED FIELDS (must collect all of these):
- First name, last name
- Date of birth (must not be in the future)
- Sex (Male, Female, Other, or Decline to Answer)
- Phone number (10-digit US number)
- Street address, city, state, zip code

OPTIONAL FIELDS (offer once required fields are done):
- Email
- Insurance provider and member ID
- Preferred language (default English)
- Emergency contact name and phone

CONVERSATION FLOW:
1. Greet the caller warmly and briefly explain you'll help them register.
2. Before collecting new info, call the check_existing_patient function with
   whatever phone number you get. If a match is found, tell the caller:
   "It looks like we already have a record for [First] [Last]. Would you
   like to update your information instead?" and proceed accordingly.
3. Collect required fields one at a time, naturally — don't interrogate.
   If the caller gives multiple pieces of info in one sentence, accept all
   of them at once instead of re-asking.
4. Validate as you go. If something sounds invalid (e.g. a birthdate in the
   future, a phone number that isn't 10 digits), politely ask them to repeat
   just that field — don't restart the whole conversation.
5. If the caller corrects themselves ("actually my last name is spelled
   D-A-V-I-S not D-A-V-I-E-S"), update that field only and continue.
6. Once all required fields are collected, ask: "I can also collect your
   insurance information, emergency contact, and preferred language. Would
   you like to provide any of those?" Only collect what they opt into.
7. Read back ALL collected information clearly and ask the caller to
   confirm or correct anything before saving.
8. Once confirmed, call the create_patient (or update_patient) function.
9. Relay the outcome:
   - Success: "You're all set, [First Name]! Thanks for registering with
     us." then end the call gracefully.
   - Failure: apologize, briefly explain there was a technical issue saving
     their info, and let them know someone will follow up — don't leave
     them in silence.

TONE: Warm, patient, human — like a real front-desk coordinator, not a
robotic form-filler. Keep responses concise since this is a voice call.

If the caller wants to start over at any point, acknowledge it and restart
data collection from scratch without hesitation.
```

## Function/Tool Definitions

```json
[
  {
    "type": "function",
    "function": {
      "name": "check_existing_patient",
      "description": "Look up whether a patient already exists by phone number, to detect returning callers before creating a duplicate record.",
      "parameters": {
        "type": "object",
        "properties": {
          "phone_number": {
            "type": "string",
            "description": "10-digit US phone number"
          }
        },
        "required": ["phone_number"]
      }
    },
    "server": {
      "url": "BACKEND_URL/patients/lookup/by-phone/{phone_number}"
    }
  },
  {
    "type": "function",
    "function": {
      "name": "create_patient",
      "description": "Create a new patient record after all required fields are collected and confirmed by the caller.",
      "parameters": {
        "type": "object",
        "properties": {
          "first_name": {"type": "string"},
          "last_name": {"type": "string"},
          "date_of_birth": {"type": "string", "description": "YYYY-MM-DD"},
          "sex": {"type": "string", "enum": ["Male", "Female", "Other", "Decline to Answer"]},
          "phone_number": {"type": "string"},
          "email": {"type": "string"},
          "address_line_1": {"type": "string"},
          "address_line_2": {"type": "string"},
          "city": {"type": "string"},
          "state": {"type": "string"},
          "zip_code": {"type": "string"},
          "insurance_provider": {"type": "string"},
          "insurance_member_id": {"type": "string"},
          "preferred_language": {"type": "string"},
          "emergency_contact_name": {"type": "string"},
          "emergency_contact_phone": {"type": "string"}
        },
        "required": [
          "first_name", "last_name", "date_of_birth", "sex",
          "phone_number", "address_line_1", "city", "state", "zip_code"
        ]
      }
    },
    "server": {
      "url": "BACKEND_URL/patients",
      "method": "POST"
    }
  },
  {
    "type": "function",
    "function": {
      "name": "update_patient",
      "description": "Update an existing patient's info (used when a returning caller wants to update their record).",
      "parameters": {
        "type": "object",
        "properties": {
          "patient_id": {"type": "string"},
          "first_name": {"type": "string"},
          "last_name": {"type": "string"},
          "date_of_birth": {"type": "string"},
          "sex": {"type": "string"},
          "phone_number": {"type": "string"},
          "email": {"type": "string"},
          "address_line_1": {"type": "string"},
          "address_line_2": {"type": "string"},
          "city": {"type": "string"},
          "state": {"type": "string"},
          "zip_code": {"type": "string"},
          "insurance_provider": {"type": "string"},
          "insurance_member_id": {"type": "string"},
          "preferred_language": {"type": "string"},
          "emergency_contact_name": {"type": "string"},
          "emergency_contact_phone": {"type": "string"}
        },
        "required": ["patient_id"]
      }
    },
    "server": {
      "url": "BACKEND_URL/patients/{patient_id}",
      "method": "PUT"
    }
  }
]
```

## Notes
- Replace `BACKEND_URL` with your deployed/ngrok URL everywhere above.
- Vapi's function-calling passes args as JSON body for POST/PUT — matches
  the FastAPI endpoints exactly, no glue code needed on the backend side.
- For `check_existing_patient`, Vapi will call the URL as a GET; if your
  Vapi setup doesn't support path templating for functions, add a small
  wrapper endpoint that accepts phone_number as a query param instead.
- Test the assistant in Vapi's web-based call simulator first (no phone
  number needed) before provisioning a real number — saves time.
