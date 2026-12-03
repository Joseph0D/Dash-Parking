"""Schemas para las vistas administrativas limitadas a parqueaderos asignados."""

from __future__ import annotations

import uuid
from decimal import Decimal

from pydantic import BaseModel, Field


class StaffParkingLotResponse(BaseModel):
    id: uuid.UUID
    name: str
    address: str

    model_config = {"from_attributes": True}


class ParkingRateUpdateRequest(BaseModel):
    price_per_minute: Decimal = Field(..., gt=0, max_digits=10, decimal_places=2)
    price_per_day: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    price_per_month: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)


class StaffParkingRateResponse(BaseModel):
    vehicle_category_id: uuid.UUID
    code: str
    name: str
    price_per_minute: Decimal | None
    price_per_day: Decimal | None
    price_per_month: Decimal | None
