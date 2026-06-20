from fastapi import APIRouter, Query

from app.api.deps import ArtworkServiceDep
from app.clients.artic import Artwork, ArtworkSearchResult

router = APIRouter(prefix="/artworks", tags=["artworks"])


@router.get("/search", response_model=ArtworkSearchResult)
async def search_artworks(
    service: ArtworkServiceDep,
    q: str = Query(min_length=1, max_length=200),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
):
    return await service.search(q, page=page, limit=limit)


@router.get("/{external_id}", response_model=Artwork)
async def get_artwork(external_id: int, service: ArtworkServiceDep):
    return await service.get_artwork(external_id)
