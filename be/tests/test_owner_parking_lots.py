from __future__ import annotations

import uuid
from datetime import UTC, datetime, time, timedelta

from sqlalchemy import select

from app.core.security import hash_password
from app.models.enums import SessionStatus, UserRole, VehicleType
from app.models.parking_session import ParkingSession
from app.models.parking_spot import ParkingSpot
from app.models.reservation import Reservation
from app.models.user import User
from app.models.vehicle import Vehicle
from app.models.vehicle_category import VehicleCategory
from app.scripts.seed import seed_vehicle_categories
from app.services.availability_service import COLOMBIA_TZ


def _register(client, db_session, email: str, account_type: str = "owner") -> tuple[dict, dict]:
    if account_type == "client":
        response = client.post(
            "/api/v1/auth/register",
            json={"name": "Client", "email": email, "password": "securepassword1"},
        )
        assert response.status_code == 201
        data = response.json()
        return data, {"Authorization": f"Bearer {data['access_token']}"}

    platform_owner = db_session.execute(
        select(User).where(User.email == "platform-test@example.com")
    ).scalar_one_or_none()
    if platform_owner is None:
        platform_owner = User(
            name="Platform Owner",
            email="platform-test@example.com",
            password_hash=hash_password("platformpassword1"),
            role=UserRole.PLATFORM_OWNER,
        )
        db_session.add(platform_owner)
        db_session.commit()
    platform_login = client.post(
        "/api/v1/auth/login",
        json={"email": "platform-test@example.com", "password": "platformpassword1"},
    )
    platform_headers = {"Authorization": f"Bearer {platform_login.json()['access_token']}"}
    created = client.post(
        "/api/v1/platform/owners",
        headers=platform_headers,
        json={"name": "Owner", "surname": "Test", "email": email},
    )
    assert created.status_code == 201, created.text
    temp_password = created.json()["temporary_password"]
    login = client.post("/api/v1/auth/login", json={"email": email, "password": temp_password})
    assert login.status_code == 200
    temporary_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    changed = client.post(
        "/api/v1/auth/change-password",
        headers=temporary_headers,
        json={"current_password": temp_password, "new_password": "securepassword1"},
    )
    assert changed.status_code == 200
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "securepassword1"},
    )
    data = login.json()
    return data, {"Authorization": f"Bearer {data['access_token']}"}


def _create_parking_lot(client, db_session, headers, identification: str = "NIT-101"):
    car = db_session.execute(
        select(VehicleCategory).where(VehicleCategory.code == VehicleType.CAR.value)
    ).scalar_one()
    response = client.post(
        "/api/v1/owner/parking-lots",
        headers=headers,
        json={
            "name": "Parqueadero Central",
            "identification": identification,
            "address": "Calle 10 # 5-20, Bogotá",
            "phone": "3001234567",
            "latitude": 4.65,
            "longitude": -74.08,
            "schedules": [
                {
                    "day_of_week": day,
                    "opens_at": None,
                    "closes_at": None,
                    "is_closed": False,
                    "is_24_hours": True,
                }
                for day in range(7)
            ],
            "inventory": [
                {
                    "vehicle_category_id": str(car.id),
                    "space_count": 2,
                    "price_per_minute": "120",
                    "price_per_day": "20000",
                    "price_per_month": None,
                }
            ],
        },
    )
    assert response.status_code == 201, response.text
    return response.json(), car


def test_seeded_vehicle_categories_allow_owner_to_create_parking_lot(client, db_session):
    db_session.query(VehicleCategory).delete()

    seed_vehicle_categories(db_session)
    db_session.commit()
    seed_vehicle_categories(db_session)
    db_session.commit()

    categories = db_session.execute(select(VehicleCategory)).scalars().all()
    assert {category.code for category in categories} == {
        vehicle_type.value for vehicle_type in VehicleType
    }

    _, headers = _register(client, db_session, "seeded-owner@example.com")
    response = client.get("/api/v1/owner/vehicle-categories", headers=headers)
    assert response.status_code == 200
    assert {category["code"] for category in response.json()} == {
        vehicle_type.value for vehicle_type in VehicleType
    }

    lot, _ = _create_parking_lot(client, db_session, headers)
    assert lot["total_capacity"] == 2


def test_owner_registration_and_parking_lot_access_are_isolated(client, db_session):
    first_owner, first_headers = _register(client, db_session, "first-owner@example.com")
    second_owner, second_headers = _register(client, db_session, "second-owner@example.com")
    assert first_owner["user"]["role"] == "owner"

    lot, _ = _create_parking_lot(client, db_session, first_headers)
    assert lot["schedule_configured"] is True
    assert lot["total_capacity"] == 2
    assert len(lot["schedules"]) == 7

    own_lots = client.get("/api/v1/owner/parking-lots", headers=first_headers)
    other_lots = client.get("/api/v1/owner/parking-lots", headers=second_headers)
    denied_detail = client.get(f"/api/v1/owner/parking-lots/{lot['id']}", headers=second_headers)
    client_user, client_headers = _register(
        client, db_session, "normal-client@example.com", account_type="client"
    )
    denied_by_role = client.get("/api/v1/owner/parking-lots", headers=client_headers)

    assert own_lots.status_code == 200 and len(own_lots.json()) == 1
    assert other_lots.status_code == 200 and other_lots.json() == []
    assert denied_detail.status_code == 404
    assert denied_by_role.status_code == 403
    assert client_user["user"]["role"] == "client"
    assert (
        client.post(
            "/api/v1/auth/register",
            json={
                "name": "Unsafe",
                "email": "unsafe-role@example.com",
                "password": "securepassword1",
                "account_type": "admin",
            },
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/auth/register",
            json={
                "name": "Unsafe Owner",
                "email": "unsafe-owner@example.com",
                "password": "securepassword1",
                "account_type": "owner",
            },
        ).status_code
        == 422
    )


def test_owner_created_administrator_is_scoped_to_assigned_lots(client, db_session):
    _, first_owner_headers = _register(client, db_session, "owner-a@example.com")
    _, second_owner_headers = _register(client, db_session, "owner-b@example.com")
    first_lot, _ = _create_parking_lot(client, db_session, first_owner_headers, "NIT-SCOPE-A")
    second_lot, _ = _create_parking_lot(client, db_session, second_owner_headers, "NIT-SCOPE-B")

    created = client.post(
        "/api/v1/owner/administrators",
        headers=first_owner_headers,
        json={
            "name": "Lot",
            "surname": "Admin",
            "email": "lot-admin@example.com",
            "parking_lot_ids": [first_lot["id"]],
        },
    )
    assert created.status_code == 201, created.text
    temp_password = created.json()["temporary_password"]
    admin_id = created.json()["user"]["id"]
    assert created.json()["user"]["must_change_password"] is True

    temporary_login = client.post(
        "/api/v1/auth/login",
        json={"email": "lot-admin@example.com", "password": temp_password},
    )
    temporary_headers = {"Authorization": f"Bearer {temporary_login.json()['access_token']}"}
    assert client.get("/api/v1/staff/parking-lots", headers=temporary_headers).status_code == 403
    assert (
        client.post(
            "/api/v1/auth/change-password",
            headers=temporary_headers,
            json={
                "current_password": temp_password,
                "new_password": "admin-password-1",
            },
        ).status_code
        == 200
    )
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "lot-admin@example.com", "password": "admin-password-1"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    assigned = client.get("/api/v1/staff/parking-lots", headers=admin_headers)
    own_occupancy = client.get(
        f"/api/v1/parking/occupancy/{first_lot['id']}", headers=admin_headers
    )
    public_occupancy = client.get("/api/v1/parking/occupancy")
    cross_occupancy = client.get(
        f"/api/v1/parking/occupancy/{second_lot['id']}", headers=admin_headers
    )
    cross_assignment = client.post(
        "/api/v1/owner/administrators",
        headers=second_owner_headers,
        json={
            "name": "Intruder",
            "surname": "Admin",
            "email": "cross-owner-admin@example.com",
            "parking_lot_ids": [first_lot["id"]],
        },
    )

    assert assigned.status_code == 200
    assert [lot["id"] for lot in assigned.json()] == [first_lot["id"]]
    assert own_occupancy.status_code == 200
    assert cross_occupancy.status_code == 404
    assert public_occupancy.status_code == 200
    assert public_occupancy.json()["total_spots"] == 0
    assert cross_assignment.status_code == 404
    assert (
        client.delete(
            f"/api/v1/owner/administrators/{admin_id}/parking-lots/{first_lot['id']}",
            headers=first_owner_headers,
        ).status_code
        == 204
    )
    assert client.get("/api/v1/staff/parking-lots", headers=admin_headers).json() == []


def test_owner_cannot_reduce_inventory_below_active_sessions(client, db_session):
    owner_data, headers = _register(client, db_session, "inventory-owner@example.com")
    lot, category = _create_parking_lot(client, db_session, headers)
    user = db_session.get(User, uuid.UUID(owner_data["user"]["id"]))
    spots = (
        db_session.execute(
            select(ParkingSpot).where(ParkingSpot.parking_lot_id == uuid.UUID(lot["id"]))
        )
        .scalars()
        .all()
    )
    for index, spot in enumerate(spots):
        vehicle = Vehicle(
            plate=f"TST{index:03d}",
            vehicle_type=VehicleType.CAR,
            vehicle_category_id=category.id,
            owner_id=user.id,
        )
        db_session.add(vehicle)
        db_session.flush()
        db_session.add(
            ParkingSession(
                vehicle_id=vehicle.id,
                spot_id=spot.id,
                entry_time=datetime.now(UTC),
                status=SessionStatus.ACTIVE,
            )
        )
    db_session.commit()

    response = client.put(
        f"/api/v1/owner/parking-lots/{lot['id']}/inventory",
        headers=headers,
        json={
            "inventory": [
                {
                    "vehicle_category_id": str(category.id),
                    "space_count": 1,
                    "price_per_minute": "150",
                    "price_per_day": None,
                    "price_per_month": None,
                }
            ]
        },
    )

    assert response.status_code == 409
    assert (
        len(
            db_session.execute(
                select(ParkingSpot).where(
                    ParkingSpot.parking_lot_id == uuid.UUID(lot["id"]),
                    ParkingSpot.is_active.is_(True),
                )
            )
            .scalars()
            .all()
        )
        == 2
    )


def test_schedule_update_cannot_exclude_a_confirmed_reservation(client, db_session):
    owner_data, headers = _register(client, db_session, "schedule-owner@example.com")
    lot, category = _create_parking_lot(client, db_session, headers, "NIT-202")
    owner = db_session.get(User, uuid.UUID(owner_data["user"]["id"]))
    vehicle = Vehicle(
        plate="SCH123",
        vehicle_type=VehicleType.CAR,
        vehicle_category_id=category.id,
        owner_id=owner.id,
    )
    db_session.add(vehicle)
    db_session.flush()
    spot = (
        db_session.execute(
            select(ParkingSpot)
            .where(ParkingSpot.parking_lot_id == uuid.UUID(lot["id"]))
            .order_by(ParkingSpot.code)
        )
        .scalars()
        .first()
    )
    local_date = datetime.now(COLOMBIA_TZ).date() + timedelta(days=3)
    local_start = datetime.combine(local_date, time(10), tzinfo=COLOMBIA_TZ)
    start = local_start.astimezone(UTC)
    end = start + timedelta(hours=1)
    db_session.add(
        Reservation(
            vehicle_id=vehicle.id,
            spot_id=spot.id,
            parking_lot_id=uuid.UUID(lot["id"]),
            vehicle_type=VehicleType.CAR,
            start_time=start,
            end_time=end,
        )
    )
    db_session.commit()

    schedules = [
        {
            "day_of_week": day,
            "opens_at": None,
            "closes_at": None,
            "is_closed": day == local_date.weekday(),
            "is_24_hours": day != local_date.weekday(),
        }
        for day in range(7)
    ]
    response = client.put(
        f"/api/v1/owner/parking-lots/{lot['id']}/schedule",
        headers=headers,
        json={"schedules": schedules},
    )
    dashboard = client.get(
        f"/api/v1/owner/parking-lots/{lot['id']}/dashboard"
        f"?report_date={local_date.isoformat()}",
        headers=headers,
    )

    assert response.status_code == 409
    assert response.json()["detail"].startswith("No puedes reducir el horario")
    assert dashboard.status_code == 200
    assert dashboard.json()["reservation_count"] == 1
    assert dashboard.json()["daily_reservations"][0]["plate"] == "SCH123"
