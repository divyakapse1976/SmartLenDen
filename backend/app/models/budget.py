
import uuid

from datetime import date
from decimal import Decimal

from sqlalchemy import (
    String,
    Date,
    DateTime,
    Numeric,
    Boolean,
    ForeignKey,
    ForeignKeyConstraint,
    CheckConstraint,
    UniqueConstraint,
    Index,
    func
)

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class Budget(Base):

    __tablename__ = "budgets"

    __table_args__ = (

        CheckConstraint(
            "amount_limit > 0",
            name="ck_budgets_positive_limit"
        ),

        CheckConstraint(
            "end_date >= start_date",
            name="ck_budgets_valid_dates"
        ),

        CheckConstraint(
            "alert_threshold > 0 AND alert_threshold <= 100",
            name="ck_budgets_alert_threshold"
        ),

        CheckConstraint(
            "transaction_type = 'expense'",
            name="ck_budgets_expense_only"
        ),

        ForeignKeyConstraint(
            ["category_id", "user_id", "transaction_type"],
            ["categories.id", "categories.user_id",
             "categories.transaction_type"],
            name="fk_budget_category_owner_type"
        ),

        UniqueConstraint(
            "user_id",
            "category_id",
            "start_date",
            "end_date",
            name="uq_budget_category_period"
        ),

        Index(
            "ix_budgets_user_period",
            "user_id",
            "start_date",
            "end_date"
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

    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False
    )

    transaction_type: Mapped[str] = mapped_column(
        String(20),
        default="expense",
        server_default="expense",
        nullable=False
    )

    amount_limit: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    end_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    alert_threshold: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        default=Decimal("80.00"),
        server_default="80.00",
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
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

    category = relationship(
        "Category",
        viewonly=True
    )
