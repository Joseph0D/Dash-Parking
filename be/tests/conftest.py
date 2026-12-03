"""
Módulo: conftest.py
Qué: Fixtures compartidos de pytest — base de datos de pruebas y cliente HTTP.
Para qué: Aislar cada test con una base de datos SQLite en memoria, para no depender de un
          PostgreSQL real corriendo en CI (ver .github/workflows/ci.yml).
Impacto: Si esta base de datos de pruebas no se resetea entre tests, un test podría "ver" datos
         de otro y dar falsos positivos/negativos.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.enums import VehicleType
from app.models.vehicle_category import VehicleCategory

TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture()
def db_session():
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()
    session.add_all(
        [
            VehicleCategory(
                code=vehicle_type.value, name=vehicle_type.value.title(), is_active=True
            )
            for vehicle_type in VehicleType
        ]
    )
    session.commit()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
