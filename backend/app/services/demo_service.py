
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException

from sqlalchemy import (
    select,
    func,
    case,
    and_,
)

from sqlalchemy.orm import Session

from app.models import User, Transaction

from app.schemas.demo import (
    DemoProfileResponse,
    DemoSessionResponse,
    DemoSummaryResponse,
)

from app.core.demo_security import (
    create_demo_token,
    DEMO_TOKEN_EXPIRE_MINUTES,
)


def profile_query():

    return (
        select(
            User.id,
            User.full_name,
            func.count(
                Transaction.id
            ).label("transaction_count"),
            func.min(
                Transaction.transaction_date
            ).label("earliest_date"),
            func.max(
                Transaction.transaction_date
            ).label("latest_date"),
        )
        .outerjoin(
            Transaction,
            and_(
                Transaction.user_id == User.id,
                Transaction.source == "dataset",
            ),
        )
        .where(
            User.account_type == "demo",
            User.is_active.is_(True),
        )
        .group_by(
            User.id,
            User.full_name,
        )
    )


def format_profile(row):

    return DemoProfileResponse(
        id=row.id,
        full_name=row.full_name,
        transaction_count=row.transaction_count,
        earliest_date=row.earliest_date,
        latest_date=row.latest_date,
    )


def list_demo_profiles(db: Session):

    statement = profile_query().order_by(
        User.full_name,
        User.id,
    )

    rows = db.execute(statement).all()

    return [
        format_profile(row)
        for row in rows
    ]


def get_demo_profile(
    db: Session,
    profile_id: UUID,
):

    statement = profile_query().where(
        User.id == profile_id
    )

    row = db.execute(
        statement
    ).one_or_none()

    if row is None:

        raise HTTPException(
            status_code=404,
            detail="Demo profile not found.",
        )

    return format_profile(row)


def start_demo_session(
    db: Session,
    profile_id: UUID,
):

    profile = get_demo_profile(
        db,
        profile_id,
    )

    return DemoSessionResponse(
        access_token=create_demo_token(
            profile_id
        ),
        expires_in=(
            DEMO_TOKEN_EXPIRE_MINUTES * 60
        ),
        profile=profile,
    )


def get_demo_summary(
    db: Session,
    profile_id: UUID,
):

    profile = get_demo_profile(
        db,
        profile_id,
    )

    statement = (
        select(
            func.coalesce(
                func.sum(
                    case(
                        (
                            Transaction.transaction_type
                            == "income",
                            Transaction.amount,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("total_income"),

            func.coalesce(
                func.sum(
                    case(
                        (
                            Transaction.transaction_type
                            == "expense",
                            Transaction.amount,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("total_expense"),
        )
        .where(
            Transaction.user_id == profile_id,
            Transaction.source == "dataset",
        )
    )

    result = db.execute(
        statement
    ).one()

    income = Decimal(result.total_income)
    expense = Decimal(result.total_expense)

    return DemoSummaryResponse(
        profile_id=profile.id,
        full_name=profile.full_name,
        transaction_count=profile.transaction_count,
        total_income=f"{income:.2f}",
        total_expense=f"{expense:.2f}",
        net_cash_flow=f"{income - expense:.2f}",
        earliest_date=profile.earliest_date,
        latest_date=profile.latest_date,
    )
