from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.security import hash_password


def production_settings(**overrides: object) -> dict[str, object]:
    values: dict[str, object] = {
        "environment": "production",
        "database_url": (
            "postgresql+psycopg://user:password@"
            "ep-example-pooler.us-east-2.aws.neon.tech/neondb?sslmode=require"
        ),
        "auto_create_tables": False,
        "auto_seed_layouts": False,
        "app_password_hash": hash_password("Senha-Forte-Para-Teste-123"),
        "jwt_secret": "x" * 64,
        "cors_origins": ["https://planilhaflow.example.com"],
        "storage_backend": "s3",
        "s3_bucket": "planilhaflow-test",
        "s3_access_key_id": "access-key",
        "s3_secret_access_key": "secret-key",
    }
    values.update(overrides)
    return values


def test_secure_production_settings_are_accepted() -> None:
    settings = Settings.model_validate(production_settings())

    assert settings.environment == "production"
    assert settings.storage_backend == "s3"


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"database_url": "sqlite:///./data.db"}, "PostgreSQL"),
        ({"cors_origins": ["http://localhost:3000"]}, "CORS_ORIGINS"),
        ({"storage_backend": "local"}, "STORAGE_BACKEND"),
        ({"jwt_secret": "short"}, "JWT_SECRET"),
    ],
)
def test_insecure_production_settings_are_rejected(
    overrides: dict[str, object], message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        Settings.model_validate(production_settings(**overrides))
