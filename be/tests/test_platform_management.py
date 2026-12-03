from __future__ import annotations

from sqlalchemy import select

from app.core.security import hash_password
from app.models.enums import UserRole, VehicleType
from app.models.user import User
from app.models.vehicle import Vehicle
from app.models.vehicle_category import VehicleCategory


def _create_user(db_session, *, name: str, email: str, role: UserRole) -> User:
    user = User(
        name=name,
        surname="Test",
        email=email,
        password_hash=hash_password("securepassword1"),
        role=role,
    )
    db_session.add(user)
    db_session.commit()
    return user


def _login(client, email: str) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "securepassword1"},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _create_lot(client, db_session, headers, identification: str) -> dict:
    category = db_session.execute(
        select(VehicleCategory).where(VehicleCategory.code == VehicleType.CAR.value)
    ).scalar_one()
    response = client.post(
        "/api/v1/owner/parking-lots",
        headers=headers,
        json={
            "name": f"Parqueadero {identification}",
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
                    "vehicle_category_id": str(category.id),
                    "space_count": 1,
                    "price_per_minute": "120",
                }
            ],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _platform_headers(client, db_session) -> tuple[User, dict[str, str]]:
    platform_owner = _create_user(
        db_session,
        name="Platform owner",
        email="platform@example.com",
        role=UserRole.PLATFORM_OWNER,
    )
    return platform_owner, _login(client, platform_owner.email)


def test_platform_owner_can_list_owners_and_all_parking_lots(client, db_session):
    _, platform_headers = _platform_headers(client, db_session)
    owner = _create_user(
        db_session,
        name="Parking owner",
        email="owner@example.com",
        role=UserRole.OWNER,
    )
    owner_headers = _login(client, owner.email)
    lot = _create_lot(client, db_session, owner_headers, "NIT-101")

    owners_response = client.get("/api/v1/platform/owners", headers=platform_headers)
    lots_response = client.get("/api/v1/platform/parking-lots", headers=platform_headers)

    assert owners_response.status_code == 200
    assert owners_response.json() == [
        {
            "id": str(owner.id),
            "name": "Parking owner",
            "surname": "Test",
            "email": "owner@example.com",
            "is_active": True,
            "parking_lot_count": 1,
        }
    ]
    assert lots_response.status_code == 200
    assert lots_response.json()[0]["id"] == lot["id"]
    assert lots_response.json()[0]["owner_email"] == owner.email
    assert "password_hash" not in lots_response.json()[0]
    assert client.get("/api/v1/platform/owners").status_code == 401
    assert client.get("/api/v1/platform/owners", headers=owner_headers).status_code == 403


def test_platform_owner_can_list_only_registered_clients(client, db_session):
    _, platform_headers = _platform_headers(client, db_session)
    customer = _create_user(
        db_session,
        name="Registered client",
        email="client@example.com",
        role=UserRole.CLIENT,
    )
    customer.document_type = "CC"
    customer.document_number = "123456789"
    customer.phone = "3001234567"
    db_session.commit()
    owner = _create_user(
        db_session,
        name="Parking owner",
        email="owner@example.com",
        role=UserRole.OWNER,
    )
    client_headers = _login(client, customer.email)
    owner_headers = _login(client, owner.email)

    response = client.get("/api/v1/platform/clients", headers=platform_headers)

    assert response.status_code == 200
    assert len(response.json()) == 1
    listed_client = response.json()[0]
    assert {
        key: listed_client[key]
        for key in (
            "id",
            "name",
            "surname",
            "document_type",
            "document_number",
            "phone",
            "email",
            "is_active",
        )
    } == {
        "id": str(customer.id),
        "name": "Registered client",
        "surname": "Test",
        "document_type": "CC",
        "document_number": "123456789",
        "phone": "3001234567",
        "email": "client@example.com",
        "is_active": True,
    }
    assert isinstance(listed_client["created_at"], str)
    assert "password_hash" not in listed_client
    assert client.get("/api/v1/platform/clients").status_code == 401
    assert client.get("/api/v1/platform/clients", headers=owner_headers).status_code == 403
    assert client.get("/api/v1/platform/clients", headers=client_headers).status_code == 403


def test_platform_owner_can_update_deactivate_and_reactivate_client(client, db_session):
    _, platform_headers = _platform_headers(client, db_session)
    customer = _create_user(
        db_session,
        name="Registered client",
        email="client@example.com",
        role=UserRole.CLIENT,
    )
    vehicle = Vehicle(
        plate="ABC123",
        vehicle_type=VehicleType.CAR,
        owner_id=customer.id,
    )
    db_session.add(vehicle)
    db_session.commit()
    other_user = _create_user(
        db_session,
        name="Other user",
        email="other@example.com",
        role=UserRole.OWNER,
    )
    client_headers = _login(client, customer.email)
    payload = {
        "name": "Updated client",
        "surname": "New surname",
        "document_type": "CC",
        "document_number": "987654321",
        "phone": "3115551234",
        "email": "updated-client@example.com",
        "is_active": False,
    }

    duplicate_email = client.patch(
        f"/api/v1/platform/clients/{customer.id}",
        headers=platform_headers,
        json={**payload, "email": other_user.email, "is_active": True},
    )
    assert duplicate_email.status_code == 409
    assert (
        client.patch(
            f"/api/v1/platform/clients/{other_user.id}",
            headers=platform_headers,
            json=payload,
        ).status_code
        == 404
    )

    disabled = client.patch(
        f"/api/v1/platform/clients/{customer.id}",
        headers=platform_headers,
        json=payload,
    )

    assert disabled.status_code == 200, disabled.text
    assert disabled.json()["name"] == "Updated client"
    assert disabled.json()["email"] == "updated-client@example.com"
    assert disabled.json()["is_active"] is False
    assert client.get("/api/v1/auth/me", headers=client_headers).status_code == 401
    assert (
        client.post(
            "/api/v1/auth/login",
            json={
                "email": "updated-client@example.com",
                "password": "securepassword1",
            },
        ).status_code
        == 401
    )
    stored_customer = db_session.get(User, customer.id)
    assert stored_customer is not None
    assert stored_customer.role == UserRole.CLIENT
    assert stored_customer.is_active is False
    assert db_session.get(Vehicle, vehicle.id) is not None
    listed_clients = client.get("/api/v1/platform/clients", headers=platform_headers).json()
    assert len(listed_clients) == 1
    assert listed_clients[0]["id"] == str(customer.id)
    assert listed_clients[0]["is_active"] is False

    reactivated = client.patch(
        f"/api/v1/platform/clients/{customer.id}",
        headers=platform_headers,
        json={**payload, "is_active": True},
    )

    assert reactivated.status_code == 200, reactivated.text
    assert reactivated.json()["is_active"] is True
    assert (
        client.post(
            "/api/v1/auth/login",
            json={
                "email": "updated-client@example.com",
                "password": "securepassword1",
            },
        ).status_code
        == 200
    )


def test_platform_owner_can_edit_and_deactivate_owner_without_changing_lots(client, db_session):
    platform_owner, platform_headers = _platform_headers(client, db_session)
    owner = _create_user(
        db_session,
        name="Parking owner",
        email="owner@example.com",
        role=UserRole.OWNER,
    )
    owner_headers = _login(client, owner.email)
    lot = _create_lot(client, db_session, owner_headers, "NIT-201")

    duplicate_email = client.patch(
        f"/api/v1/platform/owners/{owner.id}",
        headers=platform_headers,
        json={
            "name": "Parking owner",
            "surname": "Test",
            "email": platform_owner.email,
            "is_active": True,
        },
    )
    assert duplicate_email.status_code == 409
    assert (
        client.patch(
            f"/api/v1/platform/owners/{platform_owner.id}",
            headers=platform_headers,
            json={
                "name": "Platform owner",
                "surname": "Test",
                "email": platform_owner.email,
                "is_active": False,
            },
        ).status_code
        == 404
    )

    disabled = client.patch(
        f"/api/v1/platform/owners/{owner.id}",
        headers=platform_headers,
        json={
            "name": "Updated owner",
            "surname": "New surname",
            "email": "updated-owner@example.com",
            "is_active": False,
        },
    )

    assert disabled.status_code == 200, disabled.text
    assert disabled.json()["name"] == "Updated owner"
    assert disabled.json()["is_active"] is False
    assert client.get("/api/v1/owner/parking-lots", headers=owner_headers).status_code == 401
    public_lots = client.get("/api/v1/parking-lots").json()
    assert any(item["id"] == lot["id"] for item in public_lots)

    reactivated = client.patch(
        f"/api/v1/platform/owners/{owner.id}",
        headers=platform_headers,
        json={
            "name": "Updated owner",
            "surname": "New surname",
            "email": "updated-owner@example.com",
            "is_active": True,
        },
    )

    assert reactivated.status_code == 200, reactivated.text
    assert reactivated.json()["is_active"] is True
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "updated-owner@example.com", "password": "securepassword1"},
        ).status_code
        == 200
    )


def test_platform_owner_can_edit_and_toggle_parking_lot(client, db_session):
    _, platform_headers = _platform_headers(client, db_session)
    owner = _create_user(
        db_session,
        name="Parking owner",
        email="owner@example.com",
        role=UserRole.OWNER,
    )
    owner_headers = _login(client, owner.email)
    lot = _create_lot(client, db_session, owner_headers, "NIT-301")
    _create_lot(client, db_session, owner_headers, "NIT-302")
    payload = {
        "name": "Updated parking",
        "identification": "NIT-301",
        "address": "Carrera 7 # 20-30, Bogotá",
        "phone": "3115551234",
        "latitude": 4.7,
        "longitude": -74.1,
        "is_active": False,
    }

    disabled = client.patch(
        f"/api/v1/platform/parking-lots/{lot['id']}",
        headers=platform_headers,
        json=payload,
    )

    assert (
        client.patch(
            f"/api/v1/platform/parking-lots/{lot['id']}",
            headers=owner_headers,
            json=payload,
        ).status_code
        == 403
    )
    assert disabled.status_code == 200, disabled.text
    assert disabled.json()["name"] == "Updated parking"
    assert disabled.json()["owner_id"] == str(owner.id)
    assert disabled.json()["is_active"] is False
    public_lots = client.get("/api/v1/parking-lots").json()
    assert all(item["id"] != lot["id"] for item in public_lots)

    conflict = client.patch(
        f"/api/v1/platform/parking-lots/{lot['id']}",
        headers=platform_headers,
        json={**payload, "identification": "NIT-302", "is_active": True},
    )
    assert conflict.status_code == 409
    listed_lot = next(
        item
        for item in client.get("/api/v1/platform/parking-lots", headers=platform_headers).json()
        if item["id"] == lot["id"]
    )
    assert listed_lot["name"] == "Updated parking"

    activated = client.patch(
        f"/api/v1/platform/parking-lots/{lot['id']}",
        headers=platform_headers,
        json={**payload, "is_active": True},
    )
    assert activated.status_code == 200, activated.text
    assert activated.json()["is_active"] is True
    assert any(item["id"] == lot["id"] for item in client.get("/api/v1/parking-lots").json())
