
from fastapi import (
    APIRouter,
    Depends,
    status,
    Response,
)

from sqlalchemy.orm import Session

from app.database.connection import get_db

from app.models import User

from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    AuthResponse,
    UserResponse,
)

from app.services.auth_service import (
    register_user,
    login_user,
)

from app.dependencies.auth import (
    get_current_user,
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    request: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
):

    response.headers["Cache-Control"] = "no-store"

    return register_user(db, request)


@router.post(
    "/login",
    response_model=AuthResponse,
)
def login(
    request: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):

    response.headers["Cache-Control"] = "no-store"

    return login_user(db, request)


@router.get(
    "/me",
    response_model=UserResponse,
)
def get_profile(
    response: Response,
    current_user: User = Depends(
        get_current_user
    ),
):

    response.headers["Cache-Control"] = "no-store"

    return current_user
