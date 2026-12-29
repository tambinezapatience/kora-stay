import secrets
from typing import Annotated

from fastapi import Header, HTTPException, status

from app.core.config import settings


def require_internal_service_token(
    token: Annotated[str | None, Header(alias="X-Service-Token")] = None,
) -> None:
    expected = settings.fastapi_internal_service_token.get_secret_value()
    if token is None or not secrets.compare_digest(token, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid service credentials",
        )
