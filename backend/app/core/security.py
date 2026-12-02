
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import jwt

from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

from app.core.auth_config import auth_settings


password_hasher = PasswordHash.recommended()


# ==========================================
# PASSWORD HASHING
# ==========================================

def hash_password(password: str) -> str:

    return password_hasher.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:

    return password_hasher.verify(
        plain_password,
        hashed_password,
    )


# ==========================================
# JWT ACCESS TOKEN GENERATION
# ==========================================

def create_access_token(user_id: UUID) -> str:

    now = datetime.now(timezone.utc)

    expires_at = now + timedelta(
        minutes=auth_settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": expires_at,
        "nbf": now,
        "jti": str(uuid4()),
        "iss": auth_settings.JWT_ISSUER,
        "aud": auth_settings.JWT_AUDIENCE,
        "token_type": "access",
    }

    return jwt.encode(
        payload,
        auth_settings.JWT_SECRET_KEY.get_secret_value(),
        algorithm=auth_settings.JWT_ALGORITHM,
    )


# ==========================================
# JWT TOKEN VALIDATION
# ==========================================

def decode_access_token(token: str) -> UUID:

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
                    "iat",
                    "exp",
                    "nbf",
                    "jti",
                    "iss",
                    "aud",
                    "token_type",
                ]
            },
        )

        if payload.get("token_type") != "access":

            raise ValueError(
                "Invalid token type."
            )

        return UUID(payload["sub"])

    except (
        InvalidTokenError,
        ValueError,
        KeyError,
        TypeError,
    ) as error:

        raise ValueError(
            "Invalid or expired access token."
        ) from error
