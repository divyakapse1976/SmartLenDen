import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import (
    String,
    Integer,
    Numeric,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    CheckConstraint,
    Index,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class Prediction(Base):
    __tablename__ = "predictions"

    __table_args__ = (
        CheckConstraint(
            "prediction_type IN ('total_expense', 'category_expense')",
            name="ck_predictions_type",
        ),
        CheckConstraint(
            "transaction_type = 'expense'",
            name="ck_predictions_expense_only",
        ),
        CheckConstraint(
            "(prediction_type = 'total_expense' AND category_id IS NULL) "
            "OR (prediction_type = 'category_expense' "
            "AND category_id IS NOT NULL)",
            name="ck_predictions_category_required",
        ),
        CheckConstraint(
            "predicted_amount >= 0 "
            "AND predicted_amount <> 'NaN'::numeric",
            name="ck_predictions_nonnegative_amount",
        ),
        CheckConstraint(
            "lower_bound IS NULL OR "
            "(lower_bound >= 0 AND lower_bound <= predicted_amount)",
            name="ck_predictions_lower_bound",
        ),
        CheckConstraint(
            "upper_bound IS NULL OR "
            "(upper_bound >= predicted_amount "
            "AND upper_bound <> 'NaN'::numeric)",
            name="ck_predictions_upper_bound",
        ),
        CheckConstraint(
            "period_end >= period_start",
            name="ck_predictions_valid_period",
        ),
        CheckConstraint(
            "training_records >= 0",
            name="ck_predictions_training_records",
        ),
        ForeignKeyConstraint(
            ["category_id", "user_id", "transaction_type"],
            ["categories.id", "categories.user_id",
             "categories.transaction_type"],
            name="fk_prediction_category_owner_type",
            ondelete="CASCADE",
        ),
        Index(
            "ix_predictions_user_period",
            "user_id", "period_start", "period_end",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )

    transaction_type: Mapped[str] = mapped_column(
        String(20),
        default="expense",
        server_default="expense",
        nullable=False,
    )

    prediction_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    predicted_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )

    lower_bound: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), nullable=True
    )

    upper_bound: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), nullable=True
    )

    period_start: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    period_end: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    model_name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    model_version: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    training_records: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    model_metrics = mapped_column(
        JSONB, nullable=True
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    user = relationship("User")

    category = relationship(
        "Category", viewonly=True
    )