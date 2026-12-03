"""
Pruebas del flujo operativo completo: vehículo -> ingreso -> cobro -> pago (RF-001, RF-002,
RF-004, RF-005, RF-006, RF-014).
"""

import uuid
from datetime import UTC, datetime, timedelta

from app.config import settings
from app.models.enums import SessionStatus, UserRole, VehicleType
from app.models.parking_session import ParkingSession
from app.models.reservation import Reservation

from .helpers import auth_headers, create_user, seed_scoped_parking_lot


def _register_vehicle(client, headers, plate="ABC123"):
    return client.post(
        "/api/v1/vehicles",
        json={"plate": plate, "vehicle_type": "car"},
        headers=headers,
    )


def test_full_entry_to_cash_payment_flow(client, db_session):
    create_user(db_session, "client@example.com", role=UserRole.CLIENT)
    staff = create_user(db_session, "staff@example.com", role=UserRole.OPERATOR)
    lot, _ = seed_scoped_parking_lot(db_session, [staff])

    client_headers = auth_headers(client, "client@example.com")
    staff_headers = auth_headers(client, "staff@example.com")

    vehicle_resp = _register_vehicle(client, client_headers)
    assert vehicle_resp.status_code == 201

    entry_resp = client.post(
        "/api/v1/sessions/entry",
        json={
            "plate": "ABC123",
            "vehicle_type": "car",
            "parking_lot_id": str(lot.id),
        },
        headers=staff_headers,
    )
    assert entry_resp.status_code == 201
    session_id = entry_resp.json()["id"]
    assert entry_resp.json()["spot_code"] == "A-01"

    pay_resp = client.post(
        "/api/v1/payments/cash",
        json={"session_id": session_id},
        headers=staff_headers,
    )
    assert pay_resp.status_code == 200
    assert pay_resp.json()["status"] == "paid"

    occupancy = client.get(f"/api/v1/parking/occupancy/{lot.id}", headers=staff_headers).json()
    assert occupancy["available_spots"] == 1  # el espacio se liberó tras el pago


def test_virtual_payment_is_unavailable_in_production(client, db_session, monkeypatch):
    create_user(db_session, "client@example.com", role=UserRole.CLIENT)
    staff = create_user(db_session, "staff@example.com", role=UserRole.OPERATOR)
    lot, _ = seed_scoped_parking_lot(db_session, [staff])
    client_headers = auth_headers(client, "client@example.com")
    staff_headers = auth_headers(client, "staff@example.com")
    assert _register_vehicle(client, client_headers).status_code == 201

    entry_resp = client.post(
        "/api/v1/sessions/entry",
        json={
            "plate": "ABC123",
            "vehicle_type": "car",
            "parking_lot_id": str(lot.id),
        },
        headers=staff_headers,
    )
    assert entry_resp.status_code == 201
    session_id = uuid.UUID(entry_resp.json()["id"])
    monkeypatch.setattr(settings, "app_env", "production")

    response = client.post(
        "/api/v1/payments/virtual",
        json={"session_id": str(session_id)},
        headers=client_headers,
    )

    assert response.status_code == 503
    assert db_session.get(ParkingSession, session_id).status == SessionStatus.ACTIVE
    assert db_session.get(ParkingSession, session_id).payments == []


def test_entry_without_available_spot_returns_422(client, db_session):
    create_user(db_session, "client@example.com", role=UserRole.CLIENT)
    staff = create_user(db_session, "staff@example.com", role=UserRole.OPERATOR)
    lot, _ = seed_scoped_parking_lot(db_session, [staff], with_spot=False)

    client_headers = auth_headers(client, "client@example.com")
    staff_headers = auth_headers(client, "staff@example.com")
    _register_vehicle(client, client_headers)

    entry_resp = client.post(
        "/api/v1/sessions/entry",
        json={
            "plate": "ABC123",
            "vehicle_type": "car",
            "parking_lot_id": str(lot.id),
        },
        headers=staff_headers,
    )
    assert entry_resp.status_code == 422


def test_unreserved_entry_cannot_take_a_spot_reserved_for_another_vehicle(client, db_session):
    create_user(db_session, "client@example.com", role=UserRole.CLIENT)
    staff = create_user(db_session, "staff@example.com", role=UserRole.OPERATOR)
    lot, spot = seed_scoped_parking_lot(db_session, [staff])
    assert spot is not None
    client_headers = auth_headers(client, "client@example.com")
    staff_headers = auth_headers(client, "staff@example.com")
    reserved_vehicle = _register_vehicle(client, client_headers, "ABC123").json()
    _register_vehicle(client, client_headers, "XYZ789")

    now = datetime.now(UTC)
    db_session.add(
        Reservation(
            vehicle_id=uuid.UUID(reserved_vehicle["id"]),
            spot_id=spot.id,
            vehicle_type=VehicleType.CAR,
            start_time=now - timedelta(minutes=1),
            end_time=now + timedelta(hours=1),
        )
    )
    db_session.commit()

    response = client.post(
        "/api/v1/sessions/entry",
        json={
            "plate": "XYZ789",
            "vehicle_type": "car",
            "parking_lot_id": str(lot.id),
        },
        headers=staff_headers,
    )

    assert response.status_code == 422


def test_client_cannot_register_entry(client, db_session):
    """RF-001 solo lo pueden ejecutar operator/admin (require_staff)."""
    client_user = create_user(db_session, "client@example.com", role=UserRole.CLIENT)
    lot, _ = seed_scoped_parking_lot(db_session, [client_user])

    client_headers = auth_headers(client, "client@example.com")
    _register_vehicle(client, client_headers)

    entry_resp = client.post(
        "/api/v1/sessions/entry",
        json={
            "plate": "ABC123",
            "vehicle_type": "car",
            "parking_lot_id": str(lot.id),
        },
        headers=client_headers,
    )
    assert entry_resp.status_code == 403
