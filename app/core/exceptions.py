from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.clients.artic import (
    ArtworkNotFoundError,
    ArtworkRateLimitedError,
    ArtworkUnavailableError,
)
from app.services.exceptions import (
    DuplicatePlaceError,
    PlaceLimitExceededError,
    PlaceNotFoundError,
    ProjectHasVisitedPlacesError,
    ProjectNotFoundError,
    UnknownArtworkError,
)


def _error(
    status_code: int, code: str, detail: str, headers: dict[str, str] | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": code, "detail": detail},
        headers=headers,
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProjectNotFoundError)
    async def _project_not_found(request: Request, exc: ProjectNotFoundError):
        return _error(404, "project_not_found", str(exc))

    @app.exception_handler(PlaceNotFoundError)
    async def _place_not_found(request: Request, exc: PlaceNotFoundError):
        return _error(404, "place_not_found", str(exc))

    @app.exception_handler(UnknownArtworkError)
    async def _unknown_artwork(request: Request, exc: UnknownArtworkError):
        return _error(422, "artwork_not_found", str(exc))

    @app.exception_handler(DuplicatePlaceError)
    async def _duplicate_place(request: Request, exc: DuplicatePlaceError):
        return _error(409, "duplicate_place", str(exc))

    @app.exception_handler(PlaceLimitExceededError)
    async def _place_limit(request: Request, exc: PlaceLimitExceededError):
        return _error(409, "place_limit_exceeded", str(exc))

    @app.exception_handler(ProjectHasVisitedPlacesError)
    async def _has_visited(request: Request, exc: ProjectHasVisitedPlacesError):
        return _error(409, "project_has_visited_places", str(exc))

    @app.exception_handler(ArtworkNotFoundError)
    async def _artwork_not_found(request: Request, exc: ArtworkNotFoundError):
        return _error(404, "artwork_not_found", str(exc))

    @app.exception_handler(ArtworkRateLimitedError)
    async def _rate_limited(request: Request, exc: ArtworkRateLimitedError):
        headers = None
        if exc.retry_after is not None:
            headers = {"Retry-After": str(int(exc.retry_after))}
        return _error(
            503, "upstream_rate_limited", "Art Institute API rate limit", headers
        )

    @app.exception_handler(ArtworkUnavailableError)
    async def _unavailable(request: Request, exc: ArtworkUnavailableError):
        return _error(502, "upstream_unavailable", "Art Institute API is unavailable")

    # Normalize framework errors into the same {error, detail} envelope.
    @app.exception_handler(StarletteHTTPException)
    async def _http_exception(request: Request, exc: StarletteHTTPException):
        return _error(
            exc.status_code,
            "http_error",
            str(exc.detail),
            getattr(exc, "headers", None),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError):
        detail = "; ".join(
            f"{'.'.join(str(part) for part in err['loc'])}: {err['msg']}"
            for err in exc.errors()
        )
        return _error(422, "validation_error", detail or "request validation failed")
