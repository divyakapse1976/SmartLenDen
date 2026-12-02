
import uuid

from decimal import Decimal

from sqlalchemy import (
    Numeric,
    DateTime,
    ForeignKeyConstraint,
    CheckConstraint,
    UniqueConstraint,
    Index,
    func
)

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class ExpenseSplit(Base):

    __tablename__ = "expense_splits"

    __table_args__ = (

        CheckConstraint(
            "share_amount >= 0",
            name="ck_expense_splits_share_amount"
        ),

        CheckConstraint(
            "percentage IS NULL OR "
            "(percentage >= 0 AND percentage <= 100)",
            name="ck_expense_splits_percentage"
        ),

        ForeignKeyConstraint(
            ["group_expense_id", "group_id"],
            ["group_expenses.id", "group_expenses.group_id"],
            ondelete="CASCADE",
            name="fk_split_group_expense"
        ),

        ForeignKeyConstraint(
            ["member_id", "group_id"],
            ["group_members.id", "group_members.group_id"],
            name="fk_split_group_member"
        ),

        UniqueConstraint(
            "group_expense_id",
            "member_id",
            name="uq_expense_member_split"
        ),

        Index(
            "ix_expense_splits_member",
            "member_id"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    group_expense_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False
    )

    group_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False
    )

    member_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False
    )

    share_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    percentage: Mapped[Decimal | None] = mapped_column(
        Numeric(7, 4),
        nullable=True
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    expense = relationship(
        "GroupExpense",
        back_populates="splits"
    )

    member = relationship(
        "GroupMember",
        viewonly=True
    )
