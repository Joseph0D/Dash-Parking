"""
Módulo: seed.py
Qué: Crea el usuario inicial de plataforma y datos locales de tarifas, categorías y espacios.
Para qué: Que el equipo pueda levantar el sistema por primera vez y tener con qué probar
          el flujo de administración sin crear cuentas privilegiadas de demostración.
Impacto: Si no corre, el sistema arranca sin tarifas (RF-005 fallaría con NoActiveRateError) y
         sin espacios (RF-002 fallaría con NoAvailableSpotError).

Uso: python -m app.scripts.seed   (ver GUIA-EJECUCION-LOCAL.md)
Es idempotente: se puede correr varias veces sin duplicar datos.
"""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models import *  # noqa: F401,F403
from app.models.enums import SpotStatus, VehicleType
from app.models.parking_spot import ParkingSpot
from app.models.rate import Rate
from app.models.vehicle_category import VehicleCategory
from app.scripts.bootstrap_platform_owner import ensure_platform_owner

DEFAULT_RATES = {
    VehicleType.CAR: Decimal("4000"),
    VehicleType.MOTORCYCLE: Decimal("2000"),
    VehicleType.BICYCLE: Decimal("1000"),
}

SPOTS_PER_TYPE = {
    VehicleType.CAR: 10,
    VehicleType.MOTORCYCLE: 8,
    VehicleType.BICYCLE: 6,
}

ZONE_BY_TYPE = {
    VehicleType.CAR: "Zona A",
    VehicleType.MOTORCYCLE: "Zona B",
    VehicleType.BICYCLE: "Zona C",
}

PREFIX_BY_TYPE = {
    VehicleType.CAR: "A",
    VehicleType.MOTORCYCLE: "B",
    VehicleType.BICYCLE: "C",
}

VEHICLE_CATEGORY_NAMES = {
    VehicleType.CAR: "Carro",
    VehicleType.MOTORCYCLE: "Moto",
    VehicleType.BICYCLE: "Bicicleta",
    VehicleType.ELECTRIC_MOTORCYCLE: "Moto eléctrica",
    VehicleType.SCOOTER: "Patineta eléctrica",
    VehicleType.TRUCK: "Camión",
}


def seed_vehicle_categories(db: Session) -> None:
    for vehicle_type, name in VEHICLE_CATEGORY_NAMES.items():
        existing = db.execute(
            select(VehicleCategory).where(VehicleCategory.code == vehicle_type.value)
        ).scalar_one_or_none()
        if existing is None:
            db.add(
                VehicleCategory(
                    code=vehicle_type.value,
                    name=name,
                    is_active=True,
                )
            )
            print(f"[seed] Categoría de vehículo creada: {name}")


def seed_rates(db: Session) -> None:
    for vehicle_type, price in DEFAULT_RATES.items():
        existing = db.execute(
            select(Rate).where(Rate.vehicle_type == vehicle_type)
        ).scalar_one_or_none()
        if existing is None:
            db.add(Rate(vehicle_type=vehicle_type, price_per_hour=price))
            print(f"[seed] Tarifa creada: {vehicle_type.value} = ${price}/hora")


def seed_spots(db: Session) -> None:
    for vehicle_type, count in SPOTS_PER_TYPE.items():
        prefix = PREFIX_BY_TYPE[vehicle_type]
        zone = ZONE_BY_TYPE[vehicle_type]
        for i in range(1, count + 1):
            code = f"{prefix}-{i:02d}"
            existing = db.execute(
                select(ParkingSpot).where(ParkingSpot.code == code)
            ).scalar_one_or_none()
            if existing is None:
                db.add(
                    ParkingSpot(
                        code=code,
                        zone=zone,
                        vehicle_type=vehicle_type,
                        status=SpotStatus.AVAILABLE,
                    )
                )
        print(f"[seed] {count} espacios asegurados en {zone} ({vehicle_type.value})")


def run() -> None:
    if settings.app_env.casefold() == "production":
        raise RuntimeError(
            "El seed de datos de ejemplo está deshabilitado en producción"
        )
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_platform_owner(db)
        seed_vehicle_categories(db)
        seed_rates(db)
        seed_spots(db)
        db.commit()
        print("[seed] Completado.")
    finally:
        db.close()


if __name__ == "__main__":
    run()
