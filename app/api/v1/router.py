from fastapi import APIRouter

from .routes import artworks, health, places, projects

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(projects.router)
api_router.include_router(places.router)
api_router.include_router(artworks.router)
