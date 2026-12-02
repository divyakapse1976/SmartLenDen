
import uuid

from datetime import date
from decimal import Decimal

from sqlalchemy import (
    String,
    Text,
    Date,
    DateTime,
    Numeric,
    ForeignKey,
    CheckConstraint,
    Index,
    func
)

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class SavingsGoal(Base):

    __tablename__ = "savings_goals"

    __table_args__ = (

        CheckConstraint(
            "target_amount > 0",
            name="ck_savings_positive_target"
        ),

        CheckConstraint(
            "saved_amount >= 0",
            name="ck_savings_nonnegative_amount"
        ),

        CheckConstraint(
            "status IN "
            "('active', 'completed', 'paused', 'cancelled')",
            name="ck_savings_valid_status"
        ),

        CheckConstraint(
            "plant_type IN "
            "('sunflower', 'rose', 'tulip', 'lotus', 'tree')",
            name="ck_savings_plant_type"
        ),

        Index(
            "ix_savings_user_status",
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

    goal_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    target_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    saved_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        default=Decimal("0.00"),
        server_default="0.00",
        nullable=False
    )

    target_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

    plant_type: Mapped[str] = mapped_column(
        String(30),
        default="sunflower",
        server_default="sunflower",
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
