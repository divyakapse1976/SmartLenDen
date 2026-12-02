
from fastapi import (
    APIRouter,
    Depends,
    Response,
)

from sqlalchemy.orm import Session

from app.database.connection import get_db

from app.models import User

from app.schemas.demo import (
    DemoProfileResponse,
    DemoSessionRequest,
    DemoSessionResponse,
    DemoSummaryResponse,
)

from app.services.demo_service import (
    list_demo_profiles,
    start_demo_session,
    get_demo_profile,
    get_demo_summary,
)

from app.dependencies.demo import (
    get_current_demo_user,
)


router = APIRouter(
    prefix="/api/demo",
    tags=["Demo Experience"],
)


@router.get(
    "/profiles",
    response_model=list[DemoProfileResponse],
)
def profiles(
    db: Session = Depends(get_db),
):

    return list_demo_profiles(db)


@router.post(
    "/start",
    response_model=DemoSessionResponse,
)
def start(
    request: DemoSessionRequest,
    response: Response,
    db: Session = Depends(get_db),
):

    response.headers["Cache-Control"] = "no-store"

    return start_demo_session(
        db,
        request.profile_id,
    )


@router.get(
    "/me",
    response_model=DemoProfileResponse,
)
def demo_profile(
    response: Response,
    user: User = Depends(
        get_current_demo_user
    ),
    db: Session = Depends(get_db),
):

    response.headers["Cache-Control"] = "no-store"

    return get_demo_profile(
        db,
        user.id,
    )


@router.get(
    "/summary",
    response_model=DemoSummaryResponse,
)
def demo_summary(
    response: Response,
    user: User = Depends(
        get_current_demo_user
    ),
    db: Session = Depends(get_db),
):

    response.headers["Cache-Control"] = "no-store"

    return get_demo_summary(
        db,
        user.id,
    )


@router.post(
    "/switch",
    response_model=DemoSessionResponse,
)
def switch_profile(
    request: DemoSessionRequest,
    response: Response,
    current_user: User = Depends(
        get_current_demo_user
    ),
    db: Session = Depends(get_db),
):

    response.headers["Cache-Control"] = "no-store"

    return start_demo_session(
        db,
        request.profile_id,
    )
