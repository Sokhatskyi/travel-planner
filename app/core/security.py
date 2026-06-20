import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from app.core.config import get_settings

_basic = HTTPBasic(auto_error=False)

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _credentials_valid(credentials: HTTPBasicCredentials | None) -> bool:
    if credentials is None:
        return False
    settings = get_settings()
    user_ok = secrets.compare_digest(
        credentials.username.encode(), settings.BASIC_AUTH_USERNAME.encode()
    )
    password_ok = secrets.compare_digest(
        credentials.password.encode(), settings.BASIC_AUTH_PASSWORD.encode()
    )
    return user_ok and password_ok


async def auth_guard(
    request: Request,
    credentials: Annotated[HTTPBasicCredentials | None, Depends(_basic)],
) -> None:
    """Require Basic auth on writes (and on reads when the flag is enabled)."""
    settings = get_settings()
    needs_auth = request.method in WRITE_METHODS or settings.AUTH_ENABLED_FOR_READS
    if needs_auth and not _credentials_valid(credentials):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Basic"},
        )
