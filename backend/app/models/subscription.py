
import uuid

from datetime import date
from decimal import Decimal

from sqlalchemy import (
    String,
    Text,
    Date,
    DateTime,
    Numeric,
    Boolean,
    Integer,
    ForeignKey,
    CheckConstraint,
    Index,
    func
)

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class Subscription(Base):

    __tablename__ = "subscriptions"

    __table_args__ = (

        CheckConstraint(
            "amount > 0",
            name="ck_subscriptions_positive_amount"
        ),

        CheckConstraint(
            "billing_cycle IN "
            "('weekly', 'monthly', 'quarterly', "
            "'half_yearly', 'yearly')",
            name="ck_subscriptions_billing_cycle"
        ),

        CheckConstraint(
            "status IN ('active', 'paused', 'cancelled')",
            name="ck_subscriptions_valid_status"
        ),

        CheckConstraint(
            "reminder_days >= 0 AND reminder_days <= 30",
            name="ck_subscriptions_reminder_days"
        ),

        CheckConstraint(
            "next_billing_date >= start_date",
            name="ck_subscriptions_valid_dates"
        ),

        Index(
            "ix_subscriptions_user_billing",
            "user_id",
            "next_billing_date"
        ),

        Index(
            "ix_subscriptions_user_status",
            "user_id",
            "status"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    billing_cycle: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    next_billing_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    reminder_days: Mapped[int] = mapped_column(
        Integer,
        default=3,
        server_default="3",
        nullable=False
    )

    auto_renew: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        server_default="active",
        nullable=False
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    user = relationship("User")
