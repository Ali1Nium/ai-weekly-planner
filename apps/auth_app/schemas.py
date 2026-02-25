# apps/auth_app/schemas.py
from pydantic import BaseModel, field_validator
import re


class RegisterIn(BaseModel):
    phone_number: str
    password: str

    @field_validator("phone_number")
    @classmethod
    def validate_phone(cls, v):
        if not re.match(r"^\+?[0-9]{10,15}$", v):
            raise ValueError("Invalid phone number format")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class LoginIn(BaseModel):
    phone_number: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"