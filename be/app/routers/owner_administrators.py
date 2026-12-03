"""Administradores de parqueadero con membresías limitadas a lotes de su propietario."""

from __future__ import annotations

import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import require_owner
from app.core.security import hash_password
from app.database import get_db
from app.models.enums import UserRole
from app.models.parking_lot import ParkingLot
from app.models.parking_lot_member import ParkingLotMember
from app.models.user import User
from app.schemas.auth import (
    CreatedParkingAdministratorResponse,
    ManagedParkingLotResponse,
    ParkingAdministratorCreateRequest,
    ParkingAdministratorResponse,
    UserResponse,
)

router = APIRouter(prefix="/api/v1/owner/administrators", tags=["owner-administrators"])


@router.get("", response_model=list[ParkingAdministratorResponse])
def list_administrators(
    owner: User = Depends(require_owner),
    db: Session = Depends(get_db),
) -> list[ParkingAdministratorResponse]:
    rows = db.execute(
        select(User, ParkingLot)
        .join(ParkingLotMember, ParkingLotMember.user_id == User.id)
        .join(ParkingLot, ParkingLot.id == ParkingLotMember.parking_lot_id)
        .where(
            User.role == UserRole.ADMIN,
            ParkingLot.owner_id == owner.id,
        )
        .order_by(User.name, ParkingLot.name)
    ).all()
    grouped: dict[uuid.UUID, tuple[User, list[ManagedParkingLotResponse]]] = {}
    for user, lot in rows:
        entry = grouped.setdefault(user.id, (user, []))
        entry[1].append(ManagedParkingLotResponse.model_validate(lot))
    return [
        ParkingAdministratorResponse(
            user=UserResponse.model_validate(user),
            parking_lots=lots,
        )
        for user, lots in grouped.values()
    ]


@router.post(
    "",
    response_model=CreatedParkingAdministratorResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_administrator(
    payload: ParkingAdministratorCreateRequest,
    owner: User = Depends(require_owner),
    db: Session = Depends(get_db),
) -> CreatedParkingAdministratorResponse:
    lot_ids = set(payload.parking_lot_ids)
    if len(lot_ids) != len(payload.parking_lot_ids):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No repitas parqueaderos en la asignación",
        )

    lots = (
        db.execute(
            select(ParkingLot)
            .where(ParkingLot.id.in_(lot_ids), ParkingLot.owner_id == owner.id)
            .order_by(ParkingLot.name)
        )
        .scalars()
        .all()
    )
    if len(lots) != len(lot_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Uno o más parqueaderos no fueron encontrados",
        )

    email = str(payload.email).strip().lower()
    existing = db.execute(
        select(User.id).where(func.lower(User.email) == email)
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ese correo ya está registrado",
        )

    temporary_password = secrets.token_urlsafe(24)
    administrator = User(
        name=payload.name.strip(),
        surname=payload.surname.strip(),
        email=email,
        password_hash=hash_password(temporary_password),
        role=UserRole.ADMIN,
        must_change_password=True,
    )
    db.add(administrator)
    db.flush()
    db.add_all(
        [
            ParkingLotMember(
                parking_lot_id=lot.id,
                user_id=administrator.id,
                created_by=owner.id,
            )
            for lot in lots
        ]
    )
    db.commit()
    db.refresh(administrator)
    return CreatedParkingAdministratorResponse(
        user=UserResponse.model_validate(administrator),
        temporary_password=temporary_password,
        parking_lots=[ManagedParkingLotResponse.model_validate(lot) for lot in lots],
    )


@router.delete(
    "/{administrator_id}/parking-lots/{parking_lot_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    response_class=Response,
)
def remove_administrator_access(
    administrator_id: uuid.UUID,
    parking_lot_id: uuid.UUID,
    owner: User = Depends(require_owner),
    db: Session = Depends(get_db),
) -> None:
    lot = db.execute(
        select(ParkingLot.id).where(
            ParkingLot.id == parking_lot_id,
            ParkingLot.owner_id == owner.id,
        )
    ).scalar_one_or_none()
    if lot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parqueadero no encontrado",
        )

    membership = db.execute(
        select(ParkingLotMember)
        .join(User, User.id == ParkingLotMember.user_id)
        .where(
            ParkingLotMember.user_id == administrator_id,
            ParkingLotMember.parking_lot_id == parking_lot_id,
            User.role == UserRole.ADMIN,
        )
    ).scalar_one_or_none()
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Administrador no encontrado",
        )
    db.delete(membership)
    db.commit()
