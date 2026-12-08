from fastapi import APIRouter
from backend.app.api.v1.auth import router as auth_router
from backend.app.api.v1.student_portal import router as student_router
from backend.app.api.v1.admin_portal import router as admin_router
from backend.app.api.v1.integrations import router as integrations_router
from backend.app.api.v1.exports import router as exports_router
from backend.app.api.v1.manual_override import router as manual_override_router

api_v1_router = APIRouter()
api_v1_router.include_router(auth_router)
api_v1_router.include_router(student_router)
api_v1_router.include_router(admin_router)
api_v1_router.include_router(integrations_router)
api_v1_router.include_router(exports_router)
api_v1_router.include_router(manual_override_router)

__all__ = ["api_v1_router"]

