
from fastapi import (
    Depends,
    HTTPException,
    status,
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)

from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models import User

from app.core.security import decode_access_token


bearer_scheme = HTTPBearer(
    auto_error=False
)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db),
) -> User:

    authentication_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required.",
        headers={
            "WWW-Authenticate": "Bearer"
        },
    )

    if credentials is None:

        raise authentication_error

    try:

        user_id = decode_access_token(
            credentials.credentials
        )

    except ValueError:

        raise authentication_error

    user = db.get(User, user_id)

    if (
        not user
        or not user.is_active
        or user.account_type != "personal"
    ):

        raise authentication_error

    return user
