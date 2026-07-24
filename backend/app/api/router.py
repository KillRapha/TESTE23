from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import auth, dashboard, health, imports, layouts

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(layouts.router)
api_router.include_router(imports.router)
