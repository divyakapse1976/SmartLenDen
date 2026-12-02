
from uuid import UUID
from datetime import date

from pydantic import BaseModel


class DemoProfileResponse(BaseModel):

    id: UUID

    full_name: str

    transaction_count: int

    earliest_date: date | None

    latest_date: date | None


class DemoSessionRequest(BaseModel):

    profile_id: UUID


class DemoSessionResponse(BaseModel):

    access_token: str

    token_type: str = "bearer"

    account_type: str = "demo"

    expires_in: int

    profile: DemoProfileResponse


class DemoSummaryResponse(BaseModel):

    profile_id: UUID

    full_name: str

    transaction_count: int

    total_income: str

    total_expense: str

    net_cash_flow: str

    earliest_date: date | None

    latest_date: date | None
