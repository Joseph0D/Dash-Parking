"""
Módulo: seed_parking.py
Qué: Completa las contraseñas faltantes de las cuentas cliente de la base legada.
Para qué: Mantener el acceso a los datos históricos sin crear usuarios privilegiados de muestra.
Impacto: Solo credenciales de DESARROLLO (ver db/README.md); cambiarlas en cualquier despliegue
         real. Es idempotente y tolerante: si la base nueva aún no está cargada, avisa y
         termina sin error para no impedir el arranque del backend.

Uso: python -m app.scripts.seed_parking
"""

from __future__ import annotations

import os

from sqlalchemy import text
from sqlalchemy.exc import OperationalError, ProgrammingError

from app.core.security import hash_password
from app.parking_database import ParkingSessionLocal

DEMO_CLIENT_PASSWORD = os.getenv("DEMO_CLIENT_PASSWORD", "Cliente123!")


def seed() -> None:
    with ParkingSessionLocal() as db:
        db.execute(
            text(
                """
                UPDATE usuario
                SET id_rol = (SELECT id_rol FROM rol WHERE nombre_rol = 'cliente'),
                    password_hash = NULL
                WHERE lower(correo) = 'admin@dashparking.dev'
                """
            )
        )

        # 1) Usuarios existentes sin contraseña: se les asigna la de demostración de clientes.
        pending = (
            db.execute(
                text(
                    "SELECT id_usuario FROM usuario "
                    "WHERE password_hash IS NULL "
                    "AND lower(correo) <> 'admin@dashparking.dev' ORDER BY 1"
                )
            )
            .scalars()
            .all()
        )
        if pending:
            hashed = hash_password(DEMO_CLIENT_PASSWORD)  # un solo hash: mismo valor, mismo costo
            db.execute(
                text("UPDATE usuario SET password_hash = :h WHERE id_usuario = ANY(:ids)"),
                {"h": hashed, "ids": pending},
            )
        print(f"[seed_parking] Usuarios con contraseña de demostración asignada: {len(pending)}")

        db.commit()


if __name__ == "__main__":
    try:
        seed()
    except (OperationalError, ProgrammingError) as exc:
        print(
            "[seed_parking] Omitido: la base dash_parking_v2 no está disponible o sin cargar "
            f"(ver db/README.md). Detalle: {type(exc).__name__}"
        )
