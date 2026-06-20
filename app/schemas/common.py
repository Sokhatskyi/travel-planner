from pydantic import BaseModel


class Page[T](BaseModel):
    items: list[T]
    total: int
    page: int
    size: int
    pages: int

    @classmethod
    def create(cls, items: list[T], *, total: int, page: int, size: int) -> "Page[T]":
        pages = (total + size - 1) // size if size else 0
        return cls(items=items, total=total, page=page, size=size, pages=pages)


class ErrorResponse(BaseModel):
    error: str
    detail: str


# Documents the error contract in the generated OpenAPI schema.
ERROR_RESPONSES: dict[int | str, dict[str, type[ErrorResponse]]] = {
    code: {"model": ErrorResponse} for code in (401, 404, 409, 422, 502, 503)
}
