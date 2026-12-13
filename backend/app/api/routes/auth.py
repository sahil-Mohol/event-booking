from fastapi import APIRouter, status

from app.api.deps import DbSession, Now
from app.api.schemas import LoginRequest, LoginResponse, RegisterRequest, UserResponse
from app.services.auth import authenticate_user, create_access_token
from app.services.users import register_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
def register(payload: RegisterRequest, session: DbSession):
    return register_user(session, email=payload.email, password=payload.password)


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, session: DbSession, now: Now):
    user = authenticate_user(session, email=payload.email, password=payload.password)
    return LoginResponse(
        access_token=create_access_token(user.id, now=now),
        user=UserResponse.model_validate(user),
    )
