from datetime import datetime, timedelta

import jwt
from argon2.exceptions import VerificationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import User
from app.security import password_hasher

# Verified against when the email is unknown, so both failures take similar time.
_DUMMY_HASH = password_hasher.hash("dummy password for timing")


class InvalidCredentialsError(Exception):
    pass


class InvalidAccessTokenError(Exception):
    pass


def authenticate_user(session: Session, *, email: str, password: str) -> User:
    user = session.scalars(select(User).where(User.email == email.strip().lower())).one_or_none()
    try:
        password_hasher.verify(user.password_hash if user else _DUMMY_HASH, password)
    except VerificationError:
        raise InvalidCredentialsError("Invalid email or password.") from None
    if user is None:
        raise InvalidCredentialsError("Invalid email or password.")
    return user


JWT_ALGORITHM = "HS256"


def create_access_token(user_id: int, *, now: datetime) -> str:
    settings = get_settings()
    expires_at = now + timedelta(minutes=settings.jwt_expire_minutes)
    claims = {"sub": str(user_id), "exp": int(expires_at.timestamp())}
    return jwt.encode(claims, settings.jwt_secret, algorithm=JWT_ALGORITHM)


def user_id_from_token(token: str, *, now: datetime) -> int:
    """User id from a valid token; expiry is checked against `now`, not the wall clock."""
    try:
        claims = jwt.decode(
            token,
            get_settings().jwt_secret,
            algorithms=[JWT_ALGORITHM],
            options={"verify_exp": False, "require": ["sub", "exp"]},
        )
        if claims["exp"] <= now.timestamp():
            raise InvalidAccessTokenError("Token has expired.")
        return int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError) as error:
        raise InvalidAccessTokenError("Invalid access token.") from error
