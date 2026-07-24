"""
Patient Registration REST API.

Endpoints:
  GET    /patients            list (filter by last_name, date_of_birth, phone_number)
  GET    /patients/:id        get one
  POST   /patients            create
  PUT    /patients/:id        partial update
  DELETE /patients/:id        soft delete

All responses use envelope: { "data": ..., "error": null }
"""
import logging
from datetime import date, datetime
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.orm import Session
from pydantic import ValidationError, BaseModel

from app.models import Patient, init_db, get_db
from app.schemas import PatientCreate, PatientUpdate, PatientOut

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("patient_api")

app = FastAPI(title="Patient Registration API")


@app.on_event("startup")
def on_startup():
    init_db()
    logger.info("Database initialized (SQLite: patients.db)")


def envelope(data=None, error=None):
    return {"data": data, "error": error}


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    logger.warning(f"Validation error on {request.url.path}: {exc.errors()}")
    return JSONResponse(status_code=422, content=envelope(error=exc.errors()))


@app.exception_handler(ValidationError)
async def pydantic_validation_handler(request, exc):
    logger.warning(f"Validation error on {request.url.path}: {exc.errors()}")
    return JSONResponse(status_code=422, content=envelope(error=exc.errors()))


@app.get("/patients")
def list_patients(
    last_name: Optional[str] = Query(None),
    date_of_birth: Optional[date] = Query(None),
    phone_number: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Patient).filter(Patient.deleted_at.is_(None))
    if last_name:
        q = q.filter(Patient.last_name.ilike(last_name))
    if date_of_birth:
        q = q.filter(Patient.date_of_birth == date_of_birth)
    if phone_number:
        digits = "".join(c for c in phone_number if c.isdigit())
        q = q.filter(Patient.phone_number == digits)
    results = q.all()
    return envelope(data=[PatientOut.model_validate(p).model_dump() for p in results])


@app.get("/patients/{patient_id}")
def get_patient(patient_id: str, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(
        Patient.patient_id == patient_id, Patient.deleted_at.is_(None)
    ).first()
    if not patient:
        raise HTTPException(status_code=404, detail=envelope(error="Patient not found"))
    return envelope(data=PatientOut.model_validate(patient).model_dump())


@app.post("/patients", status_code=201)
def create_patient(payload: PatientCreate, db: Session = Depends(get_db)):
    patient = Patient(**payload.model_dump())
    db.add(patient)
    db.commit()
    db.refresh(patient)
    logger.info(f"Created patient {patient.patient_id}: {payload.model_dump()}")
    return envelope(data=PatientOut.model_validate(patient).model_dump())


@app.put("/patients/{patient_id}")
def update_patient(patient_id: str, payload: PatientUpdate, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(
        Patient.patient_id == patient_id, Patient.deleted_at.is_(None)
    ).first()
    if not patient:
        raise HTTPException(status_code=404, detail=envelope(error="Patient not found"))

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(patient, field, value)
    patient.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(patient)
    logger.info(f"Updated patient {patient.patient_id}: {updates}")
    return envelope(data=PatientOut.model_validate(patient).model_dump())


@app.delete("/patients/{patient_id}")
def delete_patient(patient_id: str, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(
        Patient.patient_id == patient_id, Patient.deleted_at.is_(None)
    ).first()
    if not patient:
        raise HTTPException(status_code=404, detail=envelope(error="Patient not found"))
    patient.deleted_at = datetime.utcnow()
    db.commit()
    logger.info(f"Soft-deleted patient {patient.patient_id}")
    return envelope(data={"patient_id": patient_id, "deleted": True})


@app.get("/patients/lookup/by-phone/{phone_number}")
def lookup_by_phone(phone_number: str, db: Session = Depends(get_db)):
    """
    Helper endpoint for the voice agent: check if a phone number already
    has a patient record (for duplicate detection / update-instead-of-create).
    """
    digits = "".join(c for c in phone_number if c.isdigit())
    patient = db.query(Patient).filter(
        Patient.phone_number == digits, Patient.deleted_at.is_(None)
    ).first()
    if not patient:
        return envelope(data=None)
    return envelope(data=PatientOut.model_validate(patient).model_dump())


class PhoneLookupBody(BaseModel):
    phone_number: str


@app.post("/patients/lookup-by-phone")
def lookup_by_phone_body(payload: PhoneLookupBody, db: Session = Depends(get_db)):
    """
    Same as the GET lookup, but takes phone_number in the JSON body instead
    of the URL path. Safer for voice-platform function calling, which often
    sends parameters as a body regardless of HTTP method.
    """
    digits = "".join(c for c in payload.phone_number if c.isdigit())
    patient = db.query(Patient).filter(
        Patient.phone_number == digits, Patient.deleted_at.is_(None)
    ).first()
    if not patient:
        return envelope(data=None)
    return envelope(data=PatientOut.model_validate(patient).model_dump())


class UpdatePatientBody(PatientUpdate):
    patient_id: str


@app.post("/patients/update")
def update_patient_body(payload: UpdatePatientBody, db: Session = Depends(get_db)):
    """
    Same as PUT /patients/:id, but takes patient_id in the JSON body instead
    of the URL path. Safer for voice-platform function calling.
    """
    patient = db.query(Patient).filter(
        Patient.patient_id == payload.patient_id, Patient.deleted_at.is_(None)
    ).first()
    if not patient:
        raise HTTPException(status_code=404, detail=envelope(error="Patient not found"))

    updates = payload.model_dump(exclude_unset=True, exclude={"patient_id"})
    for field, value in updates.items():
        setattr(patient, field, value)
    patient.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(patient)
    logger.info(f"Updated patient {patient.patient_id}: {updates}")
    return envelope(data=PatientOut.model_validate(patient).model_dump())


@app.post("/vapi/create-patient")
async def vapi_create_patient(request: Request, db: Session = Depends(get_db)):
    """
    Vapi-specific webhook endpoint. Vapi wraps function-call arguments in its
    own envelope: {"message": {"toolCalls": [{"id": ..., "function": {"arguments": {...}}}]}}
    and expects a response shaped like: {"results": [{"toolCallId": ..., "result": "..."}]}
    """
    body = await request.json()
    tool_calls = body.get("message", {}).get("toolCalls", [])
    results = []

    for call in tool_calls:
        tool_call_id = call.get("id")
        args = call.get("function", {}).get("arguments", {})
        # arguments can arrive as a dict or a JSON string depending on client
        if isinstance(args, str):
            import json
            try:
                args = json.loads(args)
            except Exception:
                args = {}

        try:
            payload = PatientCreate(**args)
            patient = Patient(**payload.model_dump())
            db.add(patient)
            db.commit()
            db.refresh(patient)
            logger.info(f"[Vapi] Created patient {patient.patient_id}: {args}")
            result_str = f"Success! Patient {patient.first_name} {patient.last_name} registered with ID {patient.patient_id}."
        except ValidationError as e:
            db.rollback()
            logger.warning(f"[Vapi] Validation failed: {e.errors()}")
            result_str = f"Error: could not save patient, validation failed: {e.errors()}"
        except Exception as e:
            db.rollback()
            logger.error(f"[Vapi] Unexpected error: {e}")
            result_str = f"Error: could not save patient due to a server error."

        results.append({"toolCallId": tool_call_id, "result": result_str})

    return {"results": results}


@app.get("/health")
def health():
    return {"status": "ok"}