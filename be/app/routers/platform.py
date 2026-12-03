"""Administración global a cargo del dueño de la plataforma."""

from __future__ import annotations

import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.deps import require_platform_owner
from app.core.security import hash_password
from app.database import get_db
from app.models.enums import UserRole
from app.models.parking_lot import ParkingLot
from app.models.user import User
from app.schemas.auth import ManagedAccountCreateRequest, ManagedAccountResponse, UserResponse
from app.schemas.platform import (
    PlatformClientResponse,
    PlatformClientUpdateRequest,
    PlatformOwnerResponse,
    PlatformOwnerUpdateRequest,
    PlatformParkingLotResponse,
    PlatformParkingLotUpdateRequest,
)

router = APIRouter(prefix="/api/v1/platform", tags=["platform"])


def _owner_response(owner: User, parking_lot_count: int) -> PlatformOwnerResponse:
    return PlatformOwnerResponse(
        id=owner.id,
        name=owner.name,
        surname=owner.surname,
        email=owner.email,
        is_active=owner.is_active,
        parking_lot_count=parking_lot_count,
    )


def _client_response(client: User) -> PlatformClientResponse:
    return PlatformClientResponse(
        id=client.id,
        name=client.name,
        surname=client.surname,
        document_type=client.document_type,
        document_number=client.document_number,
        phone=client.phone,
        email=client.email,
        is_active=client.is_active,
        created_at=client.created_at,
    )


def _parking_lot_response(lot: ParkingLot, owner: User | None) -> PlatformParkingLotResponse:
    owner_name = None
    if owner is not None:
        owner_name = " ".join(part for part in (owner.name, owner.surname) if part)
    return PlatformParkingLotResponse(
        id=lot.id,
        owner_id=lot.owner_id,
        owner_name=owner_name,
        owner_email=owner.email if owner is not None else None,
        name=lot.name,
        identification=lot.identification,
        address=lot.address,
        phone=lot.phone,
        latitude=lot.latitude,
        longitude=lot.longitude,
        total_capacity=lot.total_capacity,
        is_active=lot.is_active,
    )


@router.post(
    "/owners",
    response_model=ManagedAccountResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_owner(
    payload: ManagedAccountCreateRequest,
    platform_owner: User = Depends(require_platform_owner),
    db: Session = Depends(get_db),
) -> ManagedAccountResponse:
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
    owner = User(
        name=payload.name.strip(),
        surname=payload.surname.strip(),
        email=email,
        password_hash=hash_password(temporary_password),
        role=UserRole.OWNER,
        must_change_password=True,
    )
    db.add(owner)
    db.commit()
    db.refresh(owner)
    return ManagedAccountResponse(
        user=UserResponse.model_validate(owner),
        temporary_password=temporary_password,
    )


@router.get("/clients", response_model=list[PlatformClientResponse])
def list_clients(
    _platform_owner: User = Depends(require_platform_owner),
    db: Session = Depends(get_db),
) -> list[PlatformClientResponse]:
    clients = (
        db.execute(
            select(User)
            .where(User.role == UserRole.CLIENT)
            .order_by(User.created_at.desc(), User.name, User.email)
        )
        .scalars()
        .all()
    )
    return [_client_response(client) for client in clients]


@router.patch("/clients/{client_id}", response_model=PlatformClientResponse)
def update_client(
    client_id: uuid.UUID,
    payload: PlatformClientUpdateRequest,
    _platform_owner: User = Depends(require_platform_owner),
    db: Session = Depends(get_db),
) -> PlatformClientResponse:
    client = db.execute(
        select(User).where(User.id == client_id, User.role == UserRole.CLIENT)
    ).scalar_one_or_none()
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cuenta de cliente no encontrada",
        )

    email = str(payload.email).strip().lower()
    duplicate = db.execute(
        select(User.id).where(func.lower(User.email) == email, User.id != client.id)
    ).scalar_one_or_none()
    if duplicate is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ese correo ya está registrado",
        )

    client.name = payload.name
    client.surname = payload.surname
    client.document_type = payload.document_type
    client.document_number = payload.document_number
    client.phone = payload.phone
    client.email = email
    client.is_active = payload.is_active
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if (constraint and "email" in constraint) or "users.email" in str(exc.orig):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ese correo ya está registrado",
            ) from exc
        raise
    db.refresh(client)
    return _client_response(client)


@router.get("/owners", response_model=list[PlatformOwnerResponse])
def list_owners(
    _platform_owner: User = Depends(require_platform_owner),
    db: Session = Depends(get_db),
) -> list[PlatformOwnerResponse]:
    owners = (
        db.execute(
            select(User)
            .where(User.role == UserRole.OWNER)
            .order_by(User.name, User.surname, User.email)
        )
        .scalars()
        .all()
    )
    owner_ids = [owner.id for owner in owners]
    counts: dict[uuid.UUID, int] = {}
    if owner_ids:
        counts = dict(
            db.execute(
                select(ParkingLot.owner_id, func.count(ParkingLot.id))
                .where(ParkingLot.owner_id.in_(owner_ids))
                .group_by(ParkingLot.owner_id)
            ).all()
        )
    return [_owner_response(owner, counts.get(owner.id, 0)) for owner in owners]


@router.patch("/owners/{owner_id}", response_model=PlatformOwnerResponse)
def update_owner(
    owner_id: uuid.UUID,
    payload: PlatformOwnerUpdateRequest,
    _platform_owner: User = Depends(require_platform_owner),
    db: Session = Depends(get_db),
) -> PlatformOwnerResponse:
    owner = db.execute(
        select(User).where(User.id == owner_id, User.role == UserRole.OWNER)
    ).scalar_one_or_none()
    if owner is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cuenta de dueño no encontrada",
        )

    email = str(payload.email).strip().lower()
    duplicate = db.execute(
        select(User.id).where(func.lower(User.email) == email, User.id != owner.id)
    ).scalar_one_or_none()
    if duplicate is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ese correo ya está registrado",
        )

    owner.name = payload.name
    owner.surname = payload.surname
    owner.email = email
    owner.is_active = payload.is_active
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if (constraint and "email" in constraint) or "users.email" in str(exc.orig):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ese correo ya está registrado",
            ) from exc
        raise
    db.refresh(owner)
    parking_lot_count = db.execute(
        select(func.count(ParkingLot.id)).where(ParkingLot.owner_id == owner.id)
    ).scalar_one()
    return _owner_response(owner, parking_lot_count)


@router.get("/parking-lots", response_model=list[PlatformParkingLotResponse])
def list_parking_lots(
    _platform_owner: User = Depends(require_platform_owner),
    db: Session = Depends(get_db),
) -> list[PlatformParkingLotResponse]:
    rows = db.execute(
        select(ParkingLot, User)
        .outerjoin(User, ParkingLot.owner_id == User.id)
        .order_by(ParkingLot.name, ParkingLot.identification)
    ).all()
    return [_parking_lot_response(lot, owner) for lot, owner in rows]


@router.patch(
    "/parking-lots/{lot_id}",
    response_model=PlatformParkingLotResponse,
)
def update_parking_lot(
    lot_id: uuid.UUID,
    payload: PlatformParkingLotUpdateRequest,
    _platform_owner: User = Depends(require_platform_owner),
    db: Session = Depends(get_db),
) -> PlatformParkingLotResponse:
    lot = db.get(ParkingLot, lot_id)
    if lot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parqueadero no encontrado",
        )

    duplicate = db.execute(
        select(ParkingLot.id).where(
            ParkingLot.identification == payload.identification,
            ParkingLot.id != lot.id,
        )
    ).scalar_one_or_none()
    if duplicate is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Esa identificación ya está registrada",
        )

    lot.name = payload.name
    lot.identification = payload.identification
    lot.address = payload.address
    lot.phone = payload.phone
    lot.latitude = payload.latitude
    lot.longitude = payload.longitude
    lot.is_active = payload.is_active
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if (constraint and "identification" in constraint) or "parking_lots.identification" in str(
            exc.orig
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Esa identificación ya está registrada",
            ) from exc
        raise

    db.refresh(lot)
    owner = db.get(User, lot.owner_id) if lot.owner_id is not None else None
    return _parking_lot_response(lot, owner)
