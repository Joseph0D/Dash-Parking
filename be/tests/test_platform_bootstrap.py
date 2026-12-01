from __future__ import annotations

import pytest
from pydantic import SecretStr
from sqlalchemy import select

from app.config import settings
from app.core.security import hash_password, verify_password
from app.models.enums import UserRole
from app.models.user import User
from app.scripts.bootstrap_platform_owner import ensure_platform_owner


def test_platform_owner_bootstrap_promotes_existing_account(db_session, monkeypatch):
    password = "a-long-initial-platform-password"
    existing_user = User(
        name="Existing user",
        email="platform@example.com",
        password_hash=hash_password("previous-account-password"),
        role=UserRole.CLIENT,
    )
    db_session.add(existing_user)
    db_session.commit()
    original_id = existing_user.id

    monkeypatch.setattr(settings, "platform_owner_email", "platform@example.com")
    monkeypatch.setattr(settings, "platform_owner_password", SecretStr(password))

    ensure_platform_owner(db_session)

    db_session.refresh(existing_user)
    assert existing_user.id == original_id
    assert existing_user.role == UserRole.PLATFORM_OWNER
    assert existing_user.must_change_password is True
    assert verify_password(password, existing_user.password_hash)


def test_platform_owner_bootstrap_does_not_promote_inactive_account(db_session, monkeypatch):
    existing_user = User(
        name="Inactive user",
        email="platform@example.com",
        password_hash=hash_password("previous-account-password"),
        role=UserRole.CLIENT,
        is_active=False,
    )
    db_session.add(existing_user)
    db_session.commit()

    monkeypatch.setattr(settings, "platform_owner_email", "platform@example.com")
    monkeypatch.setattr(
        settings,
        "platform_owner_password",
        SecretStr("a-long-initial-platform-password"),
    )

    with pytest.raises(RuntimeError, match="está desactivada"):
        ensure_platform_owner(db_session)

    db_session.refresh(existing_user)
    assert existing_user.role == UserRole.CLIENT
    assert existing_user.is_active is False


def test_platform_owner_bootstrap_is_idempotent_and_requires_password_change(
    db_session, monkeypatch
):
    monkeypatch.setattr(settings, "platform_owner_email", "platform@example.com")
    monkeypatch.setattr(
        settings,
        "platform_owner_password",
        SecretStr("a-long-initial-platform-password"),
    )

    ensure_platform_owner(db_session)
    ensure_platform_owner(db_session)

    owners = (
        db_session.execute(select(User).where(User.role == UserRole.PLATFORM_OWNER)).scalars().all()
    )
    assert len(owners) == 1
    assert owners[0].email == "platform@example.com"
    assert owners[0].must_change_password is True


def test_platform_owner_bootstrap_fails_without_environment_credentials(db_session, monkeypatch):
    monkeypatch.setattr(settings, "platform_owner_email", None)
    monkeypatch.setattr(settings, "platform_owner_password", None)

    with pytest.raises(RuntimeError, match="PLATFORM_OWNER_EMAIL"):
        ensure_platform_owner(db_session)


def test_platform_owner_bootstrap_rejects_short_password(db_session, monkeypatch):
    monkeypatch.setattr(settings, "platform_owner_email", "platform@example.com")
    monkeypatch.setattr(settings, "platform_owner_password", SecretStr("too-short"))

    with pytest.raises(RuntimeError, match="16 y 72 bytes"):
        ensure_platform_owner(db_session)
