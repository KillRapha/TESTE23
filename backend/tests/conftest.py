from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def client(tmp_path_factory: pytest.TempPathFactory) -> Iterator[TestClient]:
    root = tmp_path_factory.mktemp("planilhaflow-tests")
    os.environ.update(
        {
            "ENVIRONMENT": "test",
            "DATABASE_URL": f"sqlite:///{root / 'test.db'}",
            "AUTO_CREATE_TABLES": "true",
            "AUTO_SEED_LAYOUTS": "true",
            "APP_USERNAME": "admin",
            "APP_PASSWORD_HASH": (
                "$argon2id$v=19$m=65536,t=3,p=4$3HrzcIIT7Fl6uV3USefnaw$"
                "gEMeuw750IxWX14U7jVAvtjXEVPKs85Vje4X070j7ik"
            ),
            "JWT_SECRET": "test-secret-with-enough-entropy-for-automated-tests",
            "STORAGE_BACKEND": "local",
            "LOCAL_STORAGE_PATH": str(root / "storage"),
            "CORS_ORIGINS": "http://localhost:3000",
        }
    )

    from app.core.config import get_settings
    from app.db.session import get_engine, get_session_factory
    from app.infrastructure.storage.factory import get_storage

    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()
    get_storage.cache_clear()

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client

    get_engine().dispose()


@pytest.fixture(scope="session")
def auth_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "Teste@123"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def sample_dir() -> Path:
    return Path(__file__).resolve().parents[1] / "sample_data"
