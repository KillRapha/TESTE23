from __future__ import annotations

from io import BytesIO

from fastapi import APIRouter, File, Form, Query, UploadFile
from fastapi.responses import StreamingResponse

from app.api.dependencies import ApiPrincipal, DbSession
from app.schemas.imports import (
    ImportBatchRead,
    ImportListResponse,
    PreviewResponse,
)
from app.services.import_service import ImportService

router = APIRouter(prefix="/imports", tags=["Importações"])


@router.post("/preview", response_model=PreviewResponse)
def preview_import(
    db: DbSession,
    _principal: ApiPrincipal,
    layout_code: str = Form(...),
    file: UploadFile = File(...),
) -> PreviewResponse:
    return ImportService(db).preview(layout_code, file)


@router.post("", response_model=ImportBatchRead)
def create_import(
    db: DbSession,
    _principal: ApiPrincipal,
    layout_code: str = Form(...),
    output_format: str = Form(default="csv"),
    split_output: bool = Form(default=False),
    rows_per_file: int = Form(
        default=5000,
        ge=1,
        le=100_000,
    ),
    files: list[UploadFile] = File(...),
) -> ImportBatchRead:
    return ImportService(db).process(
        layout_code,
        files,
        output_format=output_format,
        split_output=split_output,
        rows_per_file=rows_per_file,
    )


@router.get("", response_model=ImportListResponse)
def list_imports(
    db: DbSession,
    _principal: ApiPrincipal,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
    status: str | None = Query(default=None),
    layout_code: str | None = Query(default=None),
    search: str | None = Query(
        default=None,
        max_length=120,
    ),
) -> ImportListResponse:
    return ImportService(db).list(
        page=page,
        page_size=page_size,
        status=status,
        layout_code=layout_code,
        search=search,
    )


@router.get(
    "/{batch_id}",
    response_model=ImportBatchRead,
)
def get_import(
    batch_id: str,
    db: DbSession,
    _principal: ApiPrincipal,
) -> ImportBatchRead:
    return ImportService(db).get(batch_id)


@router.get("/{batch_id}/bundle")
def download_bundle(
    batch_id: str,
    db: DbSession,
    _principal: ApiPrincipal,
) -> StreamingResponse:
    content, filename = ImportService(
        db
    ).get_bundle(batch_id)

    return StreamingResponse(
        BytesIO(content),
        media_type="application/zip",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{filename}"'
            )
        },
    )


@router.get(
    "/{batch_id}/files/{file_id}/{artifact}"
)
def download_file_artifact(
    batch_id: str,
    file_id: str,
    artifact: str,
    db: DbSession,
    _principal: ApiPrincipal,
) -> StreamingResponse:
    content, filename, media_type = ImportService(
        db
    ).get_file_artifact(
        batch_id,
        file_id,
        artifact,
    )

    return StreamingResponse(
        BytesIO(content),
        media_type=media_type,
        headers={
            "Content-Disposition": (
                f'attachment; filename="{filename}"'
            )
        },
    )