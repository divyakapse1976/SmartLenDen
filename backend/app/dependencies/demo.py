
from fastapi import (
    Depends,
    HTTPException,
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)

from sqlalchemy.orm import Session

from app.database.connection import get_db

from app.models import User

from app.core.demo_security import (
    decode_demo_token,
)


demo_bearer = HTTPBearer(
    auto_error=False,
    scheme_name="DemoBearer",
)


def get_current_demo_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        demo_bearer
    ),
    db: Session = Depends(get_db),
) -> User:

    authentication_error = HTTPException(
        status_code=401,
        detail="Valid demo session required.",
        headers={
            "WWW-Authenticate": "Bearer"
        },
    )

    if credentials is None:

        raise authentication_error

    try:

        payload = decode_demo_token(
            credentials.credentials
        )

    except ValueError:

        raise authentication_error

    user = db.get(
        User,
        payload["profile_id"],
    )

    if (
        user is None
        or not user.is_active
        or user.account_type != "demo"
    ):

        raise authentication_error

    return user
