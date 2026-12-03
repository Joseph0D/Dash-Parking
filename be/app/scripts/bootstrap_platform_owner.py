"""Create or promote the first platform owner from deployment-only credentials."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.core.security import hash_password
from app.database import SessionLocal
from app.models.enums import UserRole
from app.models.user import User


def ensure_platform_owner(db: Session) -> None:
    existing_owner = (
        db.execute(select(User).where(User.role == UserRole.PLATFORM_OWNER)).scalars().first()
    )
    if existing_owner is not None:
        if not existing_owner.is_active:
            raise RuntimeError("La cuenta dueña de la plataforma está desactivada.")
        return

    if not settings.platform_owner_email or settings.platform_owner_password is None:
        raise RuntimeError(
            "Configura PLATFORM_OWNER_EMAIL y PLATFORM_OWNER_PASSWORD para crear "
            "el dueño inicial de la plataforma."
        )

    email = str(settings.platform_owner_email).strip().lower()
    password = settings.platform_owner_password.get_secret_value()
    if not 16 <= len(password.encode("utf-8")) <= 72:
        raise RuntimeError("PLATFORM_OWNER_PASSWORD debe tener entre 16 y 72 bytes en UTF-8.")
    existing_user = db.execute(
        select(User).where(func.lower(User.email) == email)
    ).scalar_one_or_none()
    if existing_user is not None:
        if not existing_user.is_active:
            raise RuntimeError(
                "La cuenta asociada a PLATFORM_OWNER_EMAIL está desactivada; "
                "debe activarse antes del bootstrap."
            )
        existing_user.role = UserRole.PLATFORM_OWNER
        existing_user.password_hash = hash_password(password)
        existing_user.must_change_password = True
        db.commit()
        return

    db.add(
        User(
            name="Dueño de la plataforma",
            email=email,
            password_hash=hash_password(password),
            role=UserRole.PLATFORM_OWNER,
            must_change_password=True,
        )
    )
    db.commit()


def run() -> None:
    with SessionLocal() as db:
        ensure_platform_owner(db)


if __name__ == "__main__":
    run()
