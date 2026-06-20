from collections.abc import Iterable

from app.clients.artic import (
    Artwork,
    ArtworkNotFoundError,
    ArtworkSearchResult,
    Pagination,
)


class FakeArtworkService:
    """Stands in for ArtworkService: every id exists unless listed as missing."""

    def __init__(self, *, missing: Iterable[int] = ()) -> None:
        self.missing = set(missing)
        self.calls: list[int] = []

    async def get_artwork(self, artwork_id: int) -> Artwork:
        self.calls.append(artwork_id)
        if artwork_id in self.missing:
            raise ArtworkNotFoundError(f"artwork not found: {artwork_id}")
        return Artwork(
            id=artwork_id,
            title=f"Artwork {artwork_id}",
            artist_display="Test Artist",
            date_display="1900",
            place_of_origin="France",
            image_id=f"img-{artwork_id}",
        )

    async def exists(self, artwork_id: int) -> bool:
        try:
            await self.get_artwork(artwork_id)
        except ArtworkNotFoundError:
            return False
        return True

    async def search(
        self, query: str, *, page: int = 1, limit: int = 10
    ) -> ArtworkSearchResult:
        data = [await self.get_artwork(1), await self.get_artwork(2)]
        return ArtworkSearchResult(
            data=data,
            pagination=Pagination(
                total=2,
                limit=limit,
                offset=(page - 1) * limit,
                total_pages=1,
                current_page=page,
            ),
        )
