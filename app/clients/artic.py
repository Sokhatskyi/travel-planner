import asyncio
from typing import Any

import httpx
from pydantic import BaseModel, ValidationError


class ArticError(Exception):
    """Base class for Art Institute of Chicago client failures."""


class ArtworkNotFoundError(ArticError):
    """The requested artwork id does not exist upstream (HTTP 404)."""


class ArtworkUnavailableError(ArticError):
    """The upstream API is unreachable, failing, or returning garbage."""


class ArtworkRateLimitedError(ArticError):
    """The upstream API rate-limited the request (HTTP 429)."""

    def __init__(self, retry_after: float | None = None) -> None:
        super().__init__("Art Institute API rate limit exceeded")
        self.retry_after = retry_after


class Artwork(BaseModel):
    """The subset of an Art Institute artwork we keep for a place."""

    id: int
    title: str | None = None
    artist_display: str | None = None
    date_display: str | None = None
    place_of_origin: str | None = None
    image_id: str | None = None


class Pagination(BaseModel):
    total: int
    limit: int
    offset: int
    total_pages: int
    current_page: int


class ArtworkSearchResult(BaseModel):
    data: list[Artwork]
    pagination: Pagination


def _validate[T: BaseModel](model: type[T], data: Any) -> T:
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        raise ArtworkUnavailableError(
            "malformed response from Art Institute API"
        ) from exc


def _parse_retry_after(response: httpx.Response) -> float | None:
    # Only the delta-seconds form is handled; the Art Institute API uses integer
    # seconds, so the HTTP-date form is intentionally ignored.
    value = response.headers.get("Retry-After")
    if value is None:
        return None
    try:
        return float(value)
    except ValueError:
        return None


class ArticClient:
    """Async client over the Art Institute of Chicago API.

    Maps upstream failures to domain errors and retries transient ones
    (connect/read timeouts, 5xx) a bounded number of times; never retries 404.
    """

    FIELDS = "id,title,artist_display,date_display,place_of_origin,image_id"

    def __init__(
        self,
        client: httpx.AsyncClient,
        *,
        retries: int = 2,
        backoff: float = 0.2,
    ) -> None:
        self._client = client
        self._retries = retries
        self._backoff = backoff

    async def get_artwork(self, artwork_id: int) -> Artwork:
        payload = await self._get(f"/artworks/{artwork_id}", {"fields": self.FIELDS})
        data = payload.get("data")
        if data is None:
            raise ArtworkUnavailableError(f"missing 'data' for artwork {artwork_id}")
        return _validate(Artwork, data)

    async def exists(self, artwork_id: int) -> bool:
        try:
            await self.get_artwork(artwork_id)
        except ArtworkNotFoundError:
            return False
        return True

    async def search(
        self, query: str, *, page: int = 1, limit: int = 10
    ) -> ArtworkSearchResult:
        payload = await self._get(
            "/artworks/search",
            {"q": query, "page": page, "limit": limit, "fields": self.FIELDS},
        )
        return _validate(ArtworkSearchResult, payload)

    async def _get(self, path: str, params: dict[str, object]) -> dict[str, Any]:
        for attempt in range(self._retries + 1):
            try:
                response = await self._client.get(path, params=params)
            except (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout) as exc:
                if attempt == self._retries:
                    raise ArtworkUnavailableError(str(exc)) from exc
                await asyncio.sleep(self._backoff * (attempt + 1))
                continue

            if response.status_code == httpx.codes.NOT_FOUND:
                raise ArtworkNotFoundError(f"artwork not found: {path}")
            if response.status_code == httpx.codes.TOO_MANY_REQUESTS:
                raise ArtworkRateLimitedError(_parse_retry_after(response))
            if response.status_code >= httpx.codes.INTERNAL_SERVER_ERROR:
                if attempt == self._retries:
                    raise ArtworkUnavailableError(
                        f"upstream returned {response.status_code}"
                    )
                await asyncio.sleep(self._backoff * (attempt + 1))
                continue

            # Any other non-2xx (an unexpected 4xx) is folded to "unavailable":
            # our ids and queries are controlled, so a client error is not expected.
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                raise ArtworkUnavailableError(str(exc)) from exc
            try:
                return response.json()
            except ValueError as exc:
                raise ArtworkUnavailableError(f"invalid JSON from {path}") from exc

        raise ArtworkUnavailableError("exhausted retries")  # defensive; unreachable
