from __future__ import annotations

import io
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient


def test_health_and_authentication(client: TestClient) -> None:
    assert client.get("/api/v1/health/live").status_code == 200
    wrong = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "errada"},
    )
    assert wrong.status_code == 401
    correct = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "Teste@123"},
    )
    assert correct.status_code == 200
    assert correct.json()["access_token"]


def test_seeded_layouts_are_available(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    response = client.get("/api/v1/layouts", headers=auth_headers)
    assert response.status_code == 200
    assert [item["code"] for item in response.json()] == ["100", "110"]


def test_preview_reports_valid_invalid_and_duplicate_rows(
    client: TestClient,
    auth_headers: dict[str, str],
    sample_dir: Path,
) -> None:
    with (sample_dir / "layout-100-com-erros.txt").open("rb") as source:
        response = client.post(
            "/api/v1/imports/preview",
            headers=auth_headers,
            data={"layout_code": "100"},
            files={"file": ("layout-100-com-erros.txt", source, "text/plain")},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["valid_rows"] == 3
    assert body["invalid_rows"] == 2
    assert body["duplicate_rows"] == 1
    assert {item["code"] for item in body["issues"]} >= {
        "required",
        "invalid_type",
        "duplicate",
    }


def test_import_persists_history_snapshot_and_download_bundle(
    client: TestClient,
    auth_headers: dict[str, str],
    sample_dir: Path,
) -> None:
    with (sample_dir / "layout-100-com-erros.txt").open("rb") as first, (
        sample_dir / "layout-100-valido.txt"
    ).open("rb") as second:
        response = client.post(
            "/api/v1/imports",
            headers=auth_headers,
            data={"layout_code": "100"},
            files=[
                ("files", ("com-erros.txt", first, "text/plain")),
                ("files", ("valido.txt", second, "text/plain")),
            ],
        )
    assert response.status_code == 200
    batch = response.json()
    assert batch["status"] == "completed_with_errors"
    assert batch["total_files"] == 2
    assert batch["layout_snapshot"]["code"] == "100"
    assert len(batch["layout_snapshot"]["fields"]) == 5
    assert batch["has_bundle"] is True

    history = client.get("/api/v1/imports?page=1&page_size=20", headers=auth_headers)
    assert history.status_code == 200
    assert any(item["id"] == batch["id"] for item in history.json()["items"])

    bundle = client.get(f"/api/v1/imports/{batch['id']}/bundle", headers=auth_headers)
    assert bundle.status_code == 200
    with zipfile.ZipFile(io.BytesIO(bundle.content)) as archive:
        names = set(archive.namelist())
        assert "resumo_importacao.json" in names
        assert "LEIA-ME.txt" in names
        assert any(name.startswith("resultados/") and name.endswith(".csv") for name in names)
        assert any(name.startswith("erros/") and name.endswith(".csv") for name in names)


def test_layout_update_creates_new_version(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    current = client.get("/api/v1/layouts/110", headers=auth_headers)
    assert current.status_code == 200
    original = current.json()
    payload = {
        key: value
        for key, value in original.items()
        if key not in {"id", "version", "created_at", "updated_at"}
    }
    payload["description"] = "Descrição alterada pelo teste automatizado."
    payload["fields"] = [
        {key: value for key, value in field.items() if key != "id"}
        for field in payload["fields"]
    ]

    updated = client.put("/api/v1/layouts/110", headers=auth_headers, json=payload)
    assert updated.status_code == 200
    assert updated.json()["version"] == original["version"] + 1
    assert updated.json()["description"] == payload["description"]


def test_layout_validation_error_is_safe_and_serializable(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    response = client.post(
        "/api/v1/layouts",
        headers=auth_headers,
        json={
            "code": "INVALID",
            "name": "Layout inválido",
            "parser_type": "delimiter",
            "delimiter": ";",
            "output_delimiter": ";;",
            "fields": [
                {
                    "output_name": "CODIGO",
                    "order_index": 0,
                    "source_type": "index",
                    "source_index": 0,
                    "data_type": "text",
                }
            ],
        },
    )

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "validation_error"
    assert body["errors"]
    assert all("input" not in error and "ctx" not in error for error in body["errors"])


def test_multi_space_layout_110_preview_is_valid(
    client: TestClient,
    auth_headers: dict[str, str],
    sample_dir: Path,
) -> None:
    with (sample_dir / "layout-110-valido.txt").open("rb") as source:
        response = client.post(
            "/api/v1/imports/preview",
            headers=auth_headers,
            data={"layout_code": "110"},
            files={"file": ("layout-110-valido.txt", source, "text/plain")},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["valid_rows"] == 3
    assert body["invalid_rows"] == 0
    assert body["duplicate_rows"] == 0
    assert body["rows"][0]["DESCRICAO"] == "FILTRO DE OLEO PREMIUM"
    assert body["rows"][0]["CUSTO"] == "42,90"


def test_exchanged_direct_token_can_access_api(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    exchange = client.post("/api/v1/auth/exchange", headers=auth_headers)
    assert exchange.status_code == 200
    direct_headers = {
        "Authorization": f"Bearer {exchange.json()['access_token']}"
    }

    layouts = client.get("/api/v1/layouts", headers=direct_headers)
    assert layouts.status_code == 200

    second_exchange = client.post(
        "/api/v1/auth/exchange",
        headers=direct_headers,
    )
    assert second_exchange.status_code == 401
