from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from app.api.v1.router import api_router
from app.cache import TTLCache
from app.clients.artic import ArticClient
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.services.artwork import ArtworkService


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    client = httpx.AsyncClient(
        base_url=settings.ARTIC_API_BASE_URL,
        timeout=httpx.Timeout(settings.ARTIC_HTTP_TIMEOUT),
    )
    cache = TTLCache(ttl=settings.CACHE_TTL_SECONDS)
    app.state.artwork_service = ArtworkService(ArticClient(client), cache)
    try:
        yield
    finally:
        await client.aclose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Travel Planner API",
        version="0.1.0",
        summary="Plan trips as collections of Art Institute of Chicago artworks.",
        lifespan=lifespan,
    )
    register_exception_handlers(app)
    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
