"""
Pydantic schemas: server-side validation for all patient fields,
independent of whatever the voice agent already validated.
"""
import re
from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator, ConfigDict

VALID_STATES = {
    "AL","AK","AZ","AR","CA","CO","CT","DE","FL","GA","HI","ID","IL","IN","IA",
    "KS","KY","LA","ME","MD","MA","MI","MN","MS","MO","MT","NE","NV","NH","NJ",
    "NM","NY","NC","ND","OH","OK","OR","PA","RI","SC","SD","TN","TX","UT","VT",
    "VA","WA","WV","WI","WY","DC"
}
VALID_SEX = {"Male", "Female", "Other", "Decline to Answer"}
NAME_RE = re.compile(r"^[A-Za-z\-']{1,50}$")
PHONE_RE = re.compile(r"^\d{10}$")
ZIP_RE = re.compile(r"^\d{5}(-\d{4})?$")


class PatientBase(BaseModel):
    first_name: str
    last_name: str
    date_of_birth: date
    sex: str
    phone_number: str
    email: Optional[EmailStr] = None
    address_line_1: str
    address_line_2: Optional[str] = None
    city: str
    state: str
    zip_code: str
    insurance_provider: Optional[str] = None
    insurance_member_id: Optional[str] = None
    preferred_language: Optional[str] = "English"
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None

    @field_validator("first_name", "last_name")
    @classmethod
    def validate_name(cls, v):
        if not NAME_RE.match(v):
            raise ValueError("Name must be 1-50 alphabetic characters, hyphens, or apostrophes")
        return v

    @field_validator("date_of_birth")
    @classmethod
    def validate_dob(cls, v):
        if v > date.today():
            raise ValueError("Date of birth cannot be in the future")
        return v

    @field_validator("sex")
    @classmethod
    def validate_sex(cls, v):
        if v not in VALID_SEX:
            raise ValueError(f"sex must be one of {VALID_SEX}")
        return v

    @field_validator("phone_number")
    @classmethod
    def validate_phone(cls, v):
        digits = re.sub(r"\D", "", v)
        if not PHONE_RE.match(digits):
            raise ValueError("phone_number must be a valid 10-digit US number")
        return digits

    @field_validator("emergency_contact_phone")
    @classmethod
    def validate_emergency_phone(cls, v):
        if v is None:
            return v
        digits = re.sub(r"\D", "", v)
        if not PHONE_RE.match(digits):
            raise ValueError("emergency_contact_phone must be a valid 10-digit US number")
        return digits

    @field_validator("state")
    @classmethod
    def validate_state(cls, v):
        v = v.upper()
        if v not in VALID_STATES:
            raise ValueError("state must be a valid 2-letter US state abbreviation")
        return v

    @field_validator("zip_code")
    @classmethod
    def validate_zip(cls, v):
        if not ZIP_RE.match(v):
            raise ValueError("zip_code must be 5-digit or ZIP+4 format")
        return v

    @field_validator("city")
    @classmethod
    def validate_city(cls, v):
        if not (1 <= len(v) <= 100):
            raise ValueError("city must be 1-100 characters")
        return v


class PatientCreate(PatientBase):
    pass


class PatientUpdate(BaseModel):
    """All fields optional for partial updates (PUT with partial data)."""
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[date] = None
    sex: Optional[str] = None
    phone_number: Optional[str] = None
    email: Optional[EmailStr] = None
    address_line_1: Optional[str] = None
    address_line_2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    insurance_provider: Optional[str] = None
    insurance_member_id: Optional[str] = None
    preferred_language: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None


class PatientOut(PatientBase):
    model_config = ConfigDict(from_attributes=True)
    patient_id: str
    created_at: datetime
    updated_at: datetime
