from fastapi import APIRouter, status

from app.api.deps import DbSession
from app.api.schemas import RegisterRequest, UserResponse
from app.services.users import register_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
def register(payload: RegisterRequest, session: DbSession):
    return register_user(session, email=payload.email, password=payload.password)
