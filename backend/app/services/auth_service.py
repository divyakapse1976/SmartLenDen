
from fastapi import HTTPException, status

from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User

from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    AuthResponse,
    UserResponse,
)

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)

from app.core.auth_config import auth_settings


# Used to reduce timing differences when
# a requested account does not exist.

DUMMY_PASSWORD_HASH = hash_password(
    "not-a-real-user-password"
)


def build_auth_response(
    user: User,
) -> AuthResponse:

    return AuthResponse(
        access_token=create_access_token(user.id),
        token_type="bearer",
        expires_in=(
            auth_settings.ACCESS_TOKEN_EXPIRE_MINUTES
            * 60
        ),
        user=UserResponse.model_validate(user),
    )


# ==========================================
# USER REGISTRATION
# ==========================================

def register_user(
    db: Session,
    request: RegisterRequest,
) -> AuthResponse:

    email = str(request.email).lower()

    existing_user = db.scalar(
        select(User).where(
            func.lower(User.email) == email
        )
    )

    if existing_user:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to register with this email.",
        )

    user = User(
        full_name=request.full_name,
        email=email,
        password_hash=hash_password(
            request.password
        ),
        google_id=None,
        account_type="personal",
        theme="system",
        is_active=True,
    )

    try:

        db.add(user)
        db.commit()
        db.refresh(user)

    except IntegrityError as error:

        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to register with this email.",
        ) from error

    return build_auth_response(user)


# ==========================================
# USER LOGIN
# ==========================================

def login_user(
    db: Session,
    request: LoginRequest,
) -> AuthResponse:

    user = db.scalar(
        select(User).where(
            func.lower(User.email)
            == str(request.email).lower()
        )
    )

    stored_hash = (
        user.password_hash
        if user and user.password_hash
        else DUMMY_PASSWORD_HASH
    )

    password_valid = verify_password(
        request.password,
        stored_hash,
    )

    if (
        not user
        or not user.password_hash
        or not password_valid
        or not user.is_active
        or user.account_type != "personal"
    ):

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )

    return build_auth_response(user)
