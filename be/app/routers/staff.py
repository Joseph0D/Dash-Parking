"""Endpoints administrativos que verifican la membresía de cada parqueadero."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.deps import (
    accessible_parking_lot_ids,
    require_admin,
    require_parking_lot_access,
    require_staff,
)
from app.database import get_db
from app.models.parking_lot import ParkingLot
from app.models.parking_rate import ParkingRate
from app.models.user import User
from app.models.vehicle_category import VehicleCategory
from app.schemas.staff import (
    ParkingRateUpdateRequest,
    StaffParkingLotResponse,
    StaffParkingRateResponse,
)
from app.services.availability_service import COLOMBIA_TZ

router = APIRouter(prefix="/api/v1/staff", tags=["staff"])


@router.get("/parking-lots", response_model=list[StaffParkingLotResponse])
def list_staff_parking_lots(
    staff: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[StaffParkingLotResponse]:
    lot_ids = accessible_parking_lot_ids(db, staff)
    if not lot_ids:
        return []
    lots = (
        db.execute(select(ParkingLot).where(ParkingLot.id.in_(lot_ids)).order_by(ParkingLot.name))
        .scalars()
        .all()
    )
    return [StaffParkingLotResponse.model_validate(lot) for lot in lots]


@router.get(
    "/parking-lots/{parking_lot_id}/rates",
    response_model=list[StaffParkingRateResponse],
)
def list_parking_rates(
    parking_lot_id: uuid.UUID,
    staff: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[StaffParkingRateResponse]:
    require_parking_lot_access(db, staff, parking_lot_id)
    effective_date = datetime.now(COLOMBIA_TZ).date()
    categories = (
        db.execute(
            select(VehicleCategory)
            .where(VehicleCategory.is_active.is_(True))
            .order_by(VehicleCategory.name)
        )
        .scalars()
        .all()
    )
    rates = (
        db.execute(
            select(ParkingRate).where(
                ParkingRate.parking_lot_id == parking_lot_id,
                ParkingRate.valid_from <= effective_date,
                or_(
                    ParkingRate.valid_to.is_(None),
                    ParkingRate.valid_to >= effective_date,
                ),
            )
        )
        .scalars()
        .all()
    )
    by_category = {rate.vehicle_category_id: rate for rate in rates}
    return [
        StaffParkingRateResponse(
            vehicle_category_id=category.id,
            code=category.code,
            name=category.name,
            price_per_minute=(
                by_category[category.id].price_per_minute if category.id in by_category else None
            ),
            price_per_day=(
                by_category[category.id].price_per_day if category.id in by_category else None
            ),
            price_per_month=(
                by_category[category.id].price_per_month if category.id in by_category else None
            ),
        )
        for category in categories
    ]


@router.put(
    "/parking-lots/{parking_lot_id}/rates/{vehicle_category_id}",
    response_model=StaffParkingRateResponse,
)
def update_parking_rate(
    parking_lot_id: uuid.UUID,
    vehicle_category_id: uuid.UUID,
    payload: ParkingRateUpdateRequest,
    administrator: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> StaffParkingRateResponse:
    require_parking_lot_access(db, administrator, parking_lot_id)
    category = db.execute(
        select(VehicleCategory).where(
            VehicleCategory.id == vehicle_category_id,
            VehicleCategory.is_active.is_(True),
        )
    ).scalar_one_or_none()
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tipo de vehículo no encontrado",
        )

    effective_date = datetime.now(COLOMBIA_TZ).date()
    current = db.execute(
        select(ParkingRate)
        .where(
            ParkingRate.parking_lot_id == parking_lot_id,
            ParkingRate.vehicle_category_id == vehicle_category_id,
            ParkingRate.valid_from <= effective_date,
            or_(
                ParkingRate.valid_to.is_(None),
                ParkingRate.valid_to >= effective_date,
            ),
        )
        .order_by(ParkingRate.valid_from.desc())
        .limit(1)
    ).scalar_one_or_none()
    if current is not None and current.valid_from == effective_date:
        current.price_per_minute = payload.price_per_minute
        current.price_per_day = payload.price_per_day
        current.price_per_month = payload.price_per_month
    else:
        if current is not None:
            current.valid_to = effective_date - timedelta(days=1)
        current = ParkingRate(
            parking_lot_id=parking_lot_id,
            vehicle_category_id=vehicle_category_id,
            price_per_minute=payload.price_per_minute,
            price_per_day=payload.price_per_day,
            price_per_month=payload.price_per_month,
            valid_from=effective_date,
        )
        db.add(current)

    db.commit()
    db.refresh(current)
    return StaffParkingRateResponse(
        vehicle_category_id=category.id,
        code=category.code,
        name=category.name,
        price_per_minute=current.price_per_minute,
        price_per_day=current.price_per_day,
        price_per_month=current.price_per_month,
    )
