
from datetime import (
    datetime,
    timedelta,
    timezone,
)

from uuid import UUID, uuid4

import jwt

from jwt.exceptions import InvalidTokenError

from app.core.auth_config import auth_settings


DEMO_TOKEN_EXPIRE_MINUTES = 60


def create_demo_token(
    profile_id: UUID,
) -> str:

    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(profile_id),
        "sid": str(uuid4()),
        "jti": str(uuid4()),
        "iat": now,
        "nbf": now,
        "exp": now + timedelta(
            minutes=DEMO_TOKEN_EXPIRE_MINUTES
        ),
        "iss": auth_settings.JWT_ISSUER,
        "aud": auth_settings.JWT_AUDIENCE,
        "token_type": "demo",
    }

    return jwt.encode(
        payload,
        auth_settings.JWT_SECRET_KEY.get_secret_value(),
        algorithm=auth_settings.JWT_ALGORITHM,
    )


def decode_demo_token(token: str):

    try:

        payload = jwt.decode(
            token,
            auth_settings.JWT_SECRET_KEY.get_secret_value(),
            algorithms=[
                auth_settings.JWT_ALGORITHM
            ],
            issuer=auth_settings.JWT_ISSUER,
            audience=auth_settings.JWT_AUDIENCE,
            options={
                "require": [
                    "sub",
                    "sid",
                    "jti",
                    "iat",
                    "nbf",
                    "exp",
                    "iss",
                    "aud",
                    "token_type",
                ]
            },
        )

        if payload["token_type"] != "demo":

            raise ValueError(
                "Invalid demo token type."
            )

        return {
            "profile_id": UUID(payload["sub"]),
            "session_id": UUID(payload["sid"]),
        }

    except (
        InvalidTokenError,
        ValueError,
        TypeError,
        KeyError,
    ) as error:

        raise ValueError(
            "Invalid or expired demo token."
        ) from error
