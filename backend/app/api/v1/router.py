from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth, users, assets, inspections, defects, reports, documents, search, enterprise, dashboard,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(assets.router)
api_router.include_router(inspections.router)
api_router.include_router(defects.router)
api_router.include_router(reports.router)
api_router.include_router(documents.router)
api_router.include_router(search.router)
api_router.include_router(enterprise.router)
api_router.include_router(dashboard.router)
