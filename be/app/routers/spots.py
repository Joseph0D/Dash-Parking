"""
Router: spots.py
Qué: Consulta pública de ocupación del parqueadero (RF-003).
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import require_parking_lot_access, require_staff
from app.database import get_db
from app.models.enums import SpotStatus
from app.models.parking_spot import ParkingSpot
from app.models.user import User
from app.schemas.parking_spot import OccupancySummary, ParkingSpotResponse

router = APIRouter(prefix="/api/v1/parking", tags=["parking"])


@router.get("/occupancy", response_model=OccupancySummary)
def get_occupancy(db: Session = Depends(get_db)) -> OccupancySummary:
    spots = (
        db.execute(select(ParkingSpot).where(ParkingSpot.parking_lot_id.is_(None))).scalars().all()
    )
    return _occupancy_summary(spots)


@router.get("/occupancy/{parking_lot_id}", response_model=OccupancySummary)
def get_lot_occupancy(
    parking_lot_id: uuid.UUID,
    staff: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> OccupancySummary:
    require_parking_lot_access(db, staff, parking_lot_id)
    spots = (
        db.execute(select(ParkingSpot).where(ParkingSpot.parking_lot_id == parking_lot_id))
        .scalars()
        .all()
    )
    return _occupancy_summary(spots)


def _occupancy_summary(spots: list[ParkingSpot]) -> OccupancySummary:
    occupied = sum(1 for s in spots if s.status == SpotStatus.OCCUPIED)
    reserved = sum(1 for s in spots if s.status == SpotStatus.RESERVED)
    return OccupancySummary(
        total_spots=len(spots),
        occupied_spots=occupied,
        reserved_spots=reserved,
        available_spots=len(spots) - occupied - reserved,
        spots=[ParkingSpotResponse.model_validate(s) for s in spots],
    )
