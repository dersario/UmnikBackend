from fastapi import APIRouter

from app.api.v1.admin import router as admin_router
from app.api.v1.audit import router as audit_router
from app.api.v1.auth import router as auth_router
from app.api.v1.calculations import router as calculations_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.imports import router as imports_router
from app.api.v1.incidents import router as incidents_router
from app.api.v1.network import router as network_router
from app.api.v1.resources import router as resources_router
from app.api.v1.restrictions import router as restrictions_router
from app.api.v1.scenarios import router as scenarios_router
from app.api.v1.settings import router as settings_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth_router)
api_v1_router.include_router(network_router)
api_v1_router.include_router(restrictions_router)
api_v1_router.include_router(resources_router)
api_v1_router.include_router(incidents_router)
api_v1_router.include_router(calculations_router)
api_v1_router.include_router(scenarios_router)
api_v1_router.include_router(imports_router)
api_v1_router.include_router(settings_router)
api_v1_router.include_router(dashboard_router)
api_v1_router.include_router(admin_router)
api_v1_router.include_router(audit_router)
