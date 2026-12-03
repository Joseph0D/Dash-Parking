"""
Módulo: main.py
Qué: Punto de entrada de la API de Dash Parking.
Para qué: Registra los routers y crea el esquema solo en desarrollo; producción migra antes
         de iniciar el servidor.
Impacto: Es el proceso que expone toda la funcionalidad — auth, vehículos, sesiones, reservas,
         pagos y reportes.

En desarrollo las tablas se crean automáticamente para facilitar `docker compose up`. En
producción, el contenedor aplica primero las migraciones versionadas y el servicio no modifica el
esquema al arrancar.
"""

import logging

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, engine, get_db
from app.models import *  # noqa: F401,F403  — registra todos los modelos antes de create_all
from app.routers import (
    accounts,
    auth,
    availability,
    owner_administrators,
    owner_parking_lots,
    payments,
    platform,
    rates,
    reports,
    reservas,
    reservations,
    sessions,
    spots,
    staff,
    vehicles,
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Dash Parking API",
    description="Sistema de gestión integral de un parqueadero.",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    if settings.app_env.casefold() == "production":
        settings.validate_production_config()
        return
    Base.metadata.create_all(bind=engine)


app.include_router(auth.router)
app.include_router(vehicles.router)
app.include_router(availability.router)
app.include_router(owner_parking_lots.router)
app.include_router(owner_administrators.router)
app.include_router(platform.router)
app.include_router(staff.router)
app.include_router(accounts.router)
app.include_router(reservas.router)
app.include_router(spots.router)
app.include_router(rates.router)
app.include_router(sessions.router)
app.include_router(reservations.router)
app.include_router(payments.router)
app.include_router(reports.router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Comprueba que el proceso HTTP está activo, sin depender de servicios externos."""
    return {"status": "ok"}


@app.get("/ready", tags=["health"])
def readiness_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Comprueba que el servicio puede consultar PostgreSQL antes de recibir tráfico."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.error("Database readiness check failed (%s)", type(exc).__name__)
        raise HTTPException(
            status_code=503,
            detail="La base de datos no está disponible",
        ) from exc
    return {"status": "ok", "database": "ok"}
