class ServiceError(Exception):
    """Base class for service-layer domain errors."""


class ProjectNotFoundError(ServiceError):
    def __init__(self, project_id: int) -> None:
        super().__init__(f"project {project_id} not found")
        self.project_id = project_id


class PlaceNotFoundError(ServiceError):
    def __init__(self, place_id: int) -> None:
        super().__init__(f"place {place_id} not found")
        self.place_id = place_id


class UnknownArtworkError(ServiceError):
    """A requested artwork id does not exist in the Art Institute API."""

    def __init__(self, artwork_id: int) -> None:
        super().__init__(f"artwork {artwork_id} does not exist")
        self.artwork_id = artwork_id


class DuplicatePlaceError(ServiceError):
    def __init__(self, artwork_id: int | None = None) -> None:
        if artwork_id is None:
            super().__init__("a place with this artwork is already in the project")
        else:
            super().__init__(f"artwork {artwork_id} is already in the project")
        self.artwork_id = artwork_id


class PlaceLimitExceededError(ServiceError):
    def __init__(self, limit: int) -> None:
        super().__init__(f"a project may contain at most {limit} places")
        self.limit = limit


class ProjectHasVisitedPlacesError(ServiceError):
    def __init__(self, visited_count: int) -> None:
        super().__init__(
            f"cannot delete a project with {visited_count} visited place(s)"
        )
        self.visited_count = visited_count
