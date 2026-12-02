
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
    ForeignKeyConstraint,
    CheckConstraint,
    UniqueConstraint,
    Index,
    func
)

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class GroupExpense(Base):

    __tablename__ = "group_expenses"

    __table_args__ = (

        CheckConstraint(
            "amount > 0",
            name="ck_group_expenses_positive_amount"
        ),

        CheckConstraint(
            "split_type IN ('equal', 'exact', 'percentage')",
            name="ck_group_expenses_split_type"
        ),

        ForeignKeyConstraint(
            ["paid_by", "group_id"],
            ["group_members.id", "group_members.group_id"],
            name="fk_group_expense_payer"
        ),

        UniqueConstraint(
            "id",
            "group_id",
            name="uq_group_expense_identity"
        ),

        Index(
            "ix_group_expenses_date",
            "group_id",
            "expense_date"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    group_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("expense_groups.id", ondelete="CASCADE"),
        nullable=False
    )

    paid_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False
    )

    description: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    split_type: Mapped[str] = mapped_column(
        String(20),
        default="equal",
        server_default="equal",
        nullable=False
    )

    expense_date: Mapped[date] = mapped_column(
        Date,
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

    group = relationship(
        "ExpenseGroup",
        back_populates="expenses"
    )

    payer = relationship(
        "GroupMember",
        viewonly=True
    )

    splits = relationship(
        "ExpenseSplit",
        back_populates="expense",
        cascade="all, delete-orphan",
        passive_deletes=True
    )
