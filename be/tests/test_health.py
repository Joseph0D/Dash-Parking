from unittest.mock import Mock

from sqlalchemy.exc import OperationalError


def test_health_endpoint_reports_live_process(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_endpoint_checks_database(client):
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_readiness_endpoint_returns_unavailable_when_database_fails(
    client, db_session, monkeypatch
):
    monkeypatch.setattr(
        db_session,
        "execute",
        Mock(side_effect=OperationalError("SELECT 1", {}, Exception("connection failed"))),
    )
    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {"detail": "La base de datos no está disponible"}
