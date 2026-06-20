from fastapi import APIRouter, Depends

from app.core.security import auth_guard
from app.schemas.common import ERROR_RESPONSES

from .routes import artworks, health, places, projects

api_router = APIRouter()
api_router.include_router(health.router)

guarded = [Depends(auth_guard)]
api_router.include_router(
    projects.router, dependencies=guarded, responses=ERROR_RESPONSES
)
api_router.include_router(
    places.router, dependencies=guarded, responses=ERROR_RESPONSES
)
api_router.include_router(
    artworks.router, dependencies=guarded, responses=ERROR_RESPONSES
)
