"""Schemas para la administración global de dueños y parqueaderos."""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


class PlatformClientResponse(BaseModel):
    id: uuid.UUID
    name: str
    surname: str | None
    document_type: str | None
    document_number: str | None
    phone: str | None
    email: EmailStr
    is_active: bool
    created_at: datetime


class PlatformClientUpdateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    surname: str | None = Field(default=None, max_length=120)
    document_type: str | None = Field(default=None, max_length=30)
    document_number: str | None = Field(default=None, max_length=30)
    phone: str | None = Field(default=None, pattern=r"^\d+$", max_length=30)
    email: EmailStr
    is_active: bool

    @field_validator("name", mode="before")
    @classmethod
    def trim_required_name(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("Ingresa un nombre válido")
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Ingresa al menos dos caracteres")
        return value

    @field_validator(
        "surname", "document_type", "document_number", "phone", mode="before"
    )
    @classmethod
    def trim_optional_fields(cls, value: str | None) -> str | None:
        if value is not None and not isinstance(value, str):
            raise ValueError("Ingresa un valor de texto válido")
        value = value.strip() if value is not None else None
        return value or None


class PlatformOwnerResponse(BaseModel):
    id: uuid.UUID
    name: str
    surname: str | None
    email: EmailStr
    is_active: bool
    parking_lot_count: int


class PlatformOwnerUpdateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    surname: str | None = Field(default=None, max_length=120)
    email: EmailStr
    is_active: bool

    @field_validator("name", mode="before")
    @classmethod
    def trim_required_names(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Ingresa al menos dos caracteres")
        return value

    @field_validator("surname", mode="before")
    @classmethod
    def trim_optional_surname(cls, value: str | None) -> str | None:
        value = value.strip() if value is not None else None
        return value or None


class PlatformParkingLotResponse(BaseModel):
    id: uuid.UUID
    owner_id: uuid.UUID | None
    owner_name: str | None
    owner_email: EmailStr | None
    name: str
    identification: str
    address: str
    phone: str | None
    latitude: float | None
    longitude: float | None
    total_capacity: int
    is_active: bool


class PlatformParkingLotUpdateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    identification: str = Field(..., min_length=1, max_length=40)
    address: str = Field(..., min_length=3, max_length=255)
    phone: str | None = Field(default=None, max_length=30)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    is_active: bool

    @field_validator("name", "identification", "address", mode="before")
    @classmethod
    def trim_required_fields(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Este campo es obligatorio")
        return value

    @field_validator("phone", mode="before")
    @classmethod
    def trim_optional_phone(cls, value: str | None) -> str | None:
        value = value.strip() if value is not None else None
        return value or None
