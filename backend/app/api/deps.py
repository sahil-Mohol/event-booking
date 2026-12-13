from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User
from app.services.auth import InvalidAccessTokenError, user_id_from_token


def get_now() -> datetime:
    """The current time; tests override this dependency with a fixed clock."""
    return datetime.now(UTC)


DbSession = Annotated[Session, Depends(get_db)]
Now = Annotated[datetime, Depends(get_now)]

# auto_error=False: a missing or non-Bearer header is handled below as 401.
_bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    session: DbSession,
    now: Now,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
) -> User:
    if credentials is None:
        raise _unauthorized("Not authenticated.")
    try:
        user_id = user_id_from_token(credentials.credentials, now=now)
    except InvalidAccessTokenError:
        raise _unauthorized("Invalid or expired token.") from None
    # Re-read from the database: a deleted user loses access immediately.
    user = session.get(User, user_id)
    if user is None:
        raise _unauthorized("Invalid or expired token.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required.")
    return user


AdminUser = Annotated[User, Depends(require_admin)]
