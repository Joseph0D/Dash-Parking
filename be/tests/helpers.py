"""Utilidades compartidas entre tests para reducir repetición de setup."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from app.core.security import hash_password
from app.models.enums import UserRole, VehicleType
from app.models.parking_lot import ParkingLot
from app.models.parking_lot_member import ParkingLotMember
from app.models.parking_rate import ParkingRate
from app.models.parking_spot import ParkingSpot
from app.models.rate import Rate
from app.models.user import User
from app.models.vehicle_category import VehicleCategory


def create_user(
    db_session, email: str, role: UserRole = UserRole.CLIENT, password: str = "supersecret1"
) -> User:
    user = User(name="Test User", email=email, password_hash=hash_password(password), role=role)
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def auth_headers(client, email: str, password: str = "supersecret1") -> dict:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def seed_rate(db_session, vehicle_type: VehicleType = VehicleType.CAR, price: str = "4000") -> Rate:
    from decimal import Decimal

    rate = Rate(vehicle_type=vehicle_type, price_per_hour=Decimal(price))
    db_session.add(rate)
    db_session.commit()
    return rate


def seed_spot(db_session, code: str = "A-01", vehicle_type: VehicleType = VehicleType.CAR):
    spot = ParkingSpot(code=code, zone="Zona A", vehicle_type=vehicle_type)
    db_session.add(spot)
    db_session.commit()
    return spot


def seed_scoped_parking_lot(
    db_session,
    staff_users: list[User],
    *,
    code: str = "A-01",
    price_per_minute: str = "66.67",
    with_spot: bool = True,
) -> tuple[ParkingLot, ParkingSpot | None]:
    category = db_session.query(VehicleCategory).filter_by(code=VehicleType.CAR.value).one()
    lot = ParkingLot(
        name="Test Parking Lot",
        identification=f"TEST-{uuid.uuid4()}",
        address="Test address",
        total_capacity=1,
    )
    db_session.add(lot)
    db_session.flush()

    rate = ParkingRate(
        parking_lot_id=lot.id,
        vehicle_category_id=category.id,
        price_per_minute=Decimal(price_per_minute),
        valid_from=date.today(),
    )
    db_session.add(rate)
    spot = None
    if with_spot:
        spot = ParkingSpot(
            code=code,
            zone="Zona A",
            vehicle_type=VehicleType.CAR,
            vehicle_category_id=category.id,
            parking_lot_id=lot.id,
        )
        db_session.add(spot)

    db_session.add_all(
        [
            ParkingLotMember(
                parking_lot_id=lot.id,
                user_id=staff.id,
                created_by=staff.id,
            )
            for staff in staff_users
        ]
    )
    db_session.commit()
    return lot, spot
