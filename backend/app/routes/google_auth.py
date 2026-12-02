
from fastapi import (
    APIRouter,
    Depends,
    Response,
)

from sqlalchemy.orm import Session

from app.database.connection import get_db

from app.schemas.google_auth import (
    GoogleLoginRequest,
)

from app.schemas.auth import AuthResponse

from app.services.google_auth_service import (
    authenticate_google,
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Google Authentication"],
)


@router.post(
    "/google",
    response_model=AuthResponse,
)
def google_login(
    request: GoogleLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):

    response.headers["Cache-Control"] = "no-store"

    return authenticate_google(
        db,
        request.credential,
    )
