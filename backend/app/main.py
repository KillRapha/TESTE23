from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import APP_VERSION
from app.api.router import api_router
from app.core.config import get_settings
from app.core.exceptions import ConflictError, DomainError, NotFoundError
from app.core.logging import configure_logging
from app.db.base import Base
from app.db.session import get_engine, get_session_factory
from app.scripts.seed_layouts import seed_layouts

settings = get_settings()
configure_logging(settings.log_level)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=get_engine())
    if settings.auto_seed_layouts:
        with get_session_factory()() as session:
            seed_layouts(session)
    yield


app = FastAPI(
    title=settings.app_name,
    version=APP_VERSION,
    docs_url=None if settings.environment == "production" else "/docs",
    redoc_url=None if settings.environment == "production" else "/redoc",
    openapi_url=None if settings.environment == "production" else "/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
    expose_headers=["Content-Disposition", "X-Request-ID"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if settings.environment == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if request.url.path.startswith(settings.api_v1_prefix):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(DomainError)
async def domain_error_handler(_request: Request, exc: DomainError) -> JSONResponse:
    status_code = 400
    if isinstance(exc, NotFoundError):
        status_code = 404
    elif isinstance(exc, ConflictError):
        status_code = 409
    return JSONResponse(
        status_code=status_code,
        content={"detail": exc.message, "code": exc.code},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    # Never echo Pydantic's ``input`` field: it could contain a password, token
    # or a large portion of an uploaded payload. ``ctx`` can also contain
    # non-JSON-serializable exception objects.
    errors = [
        {
            "loc": list(error.get("loc", ())),
            "msg": _clean_validation_message(str(error.get("msg", "Valor inválido."))),
            "type": str(error.get("type", "validation_error")),
        }
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Os dados enviados são inválidos.",
            "code": "validation_error",
            "errors": errors,
        },
    )


def _clean_validation_message(message: str) -> str:
    prefixes = ("Value error, ", "Assertion failed, ")
    for prefix in prefixes:
        if message.startswith(prefix):
            return message.removeprefix(prefix)
    translations = {
        "Field required": "Campo obrigatório.",
        "Input should be a valid string": "Informe um texto válido.",
        "Input should be a valid integer": "Informe um número inteiro válido.",
        "Input should be a valid boolean": "Informe uma opção válida.",
    }
    return translations.get(message, message)


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {
        "service": "PlanilhaFlow API",
        "health": f"{settings.api_v1_prefix}/health/live",
    }


app.include_router(api_router, prefix=settings.api_v1_prefix)
