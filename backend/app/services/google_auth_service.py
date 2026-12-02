
from fastapi import HTTPException

from google.oauth2 import id_token
from google.auth.transport import requests
from google.auth.exceptions import GoogleAuthError

from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User

from app.core.google_config import google_settings

from app.services.auth_service import (
    build_auth_response,
)


def authenticate_google(
    db: Session,
    credential: str,
):

    client_id = google_settings.GOOGLE_CLIENT_ID

    if not client_id.endswith(
        ".apps.googleusercontent.com"
    ):

        raise HTTPException(
            status_code=503,
            detail="Google Sign-In is not configured.",
        )

    # Verify Google's signature, issuer,
    # audience and token expiration.

    try:

        google_user = id_token.verify_oauth2_token(
            credential,
            requests.Request(),
            client_id,
        )

    except ValueError as error:

        raise HTTPException(
            status_code=401,
            detail="Invalid Google credential.",
        ) from error

    except GoogleAuthError as error:

        raise HTTPException(
            status_code=503,
            detail="Google verification unavailable.",
        ) from error

    google_id = google_user.get("sub")
    email = google_user.get("email")
    email_verified = google_user.get(
        "email_verified"
    )

    if (
        not google_id
        or not email
        or email_verified is not True
    ):

        raise HTTPException(
            status_code=401,
            detail="Verified Google account required.",
        )

    email = email.strip().lower()

    if len(email) > 255 or len(google_id) > 255:

        raise HTTPException(
            status_code=400,
            detail="Invalid Google account details.",
        )

    # Find an existing Google-linked account.

    user = db.scalar(
        select(User).where(
            User.google_id == google_id
        )
    )

    if user:

        if (
            not user.is_active
            or user.account_type != "personal"
        ):

            raise HTTPException(
                status_code=403,
                detail="Account unavailable.",
            )

        return build_auth_response(user)

    # Prevent unsafe automatic account linking.

    existing_email = db.scalar(
        select(User).where(
            func.lower(User.email) == email
        )
    )

    if existing_email:

        raise HTTPException(
            status_code=409,
            detail=(
                "An account already exists with this email. "
                "Use your original sign-in method."
            ),
        )

    # Create a new personal account.

    full_name = (
        google_user.get("name")
        or "SmartLenDen User"
    )

    full_name = " ".join(
        full_name.split()
    )[:150]

    user = User(
        full_name=full_name,
        email=email,
        password_hash=None,
        google_id=google_id,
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
            status_code=409,
            detail="Unable to create Google account.",
        ) from error

    return build_auth_response(user)
