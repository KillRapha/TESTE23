from __future__ import annotations

from pydantic import SecretStr

from app.core.config import Settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_credentials,
)


def settings() -> Settings:
    password_hash = hash_password("SenhaForte@123")
    return Settings(
        environment="test",
        app_username="interno",
        app_password_hash=password_hash,
        jwt_secret=SecretStr("unit-test-secret-that-is-not-used-in-production"),
        auto_create_tables=True,
        storage_backend="local",
    )


def test_password_is_hashed_and_verified() -> None:
    config = settings()
    assert config.app_password_hash.startswith("$argon2")
    assert verify_credentials("interno", "SenhaForte@123", config)
    assert not verify_credentials("interno", "incorreta", config)


def test_token_round_trip_preserves_audience() -> None:
    config = settings()
    token, expires_at = create_access_token(
        username="interno",
        audience="planilhaflow-web",
        expires_minutes=5,
        settings=config,
    )
    principal = decode_access_token(
        token,
        accepted_audiences=["planilhaflow-web"],
        settings=config,
    )
    assert principal.username == "interno"
    assert principal.audience == "planilhaflow-web"
    assert principal.expires_at == expires_at
