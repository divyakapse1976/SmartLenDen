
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
    Index,
    func
)

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class Settlement(Base):

    __tablename__ = "settlements"

    __table_args__ = (

        CheckConstraint(
            "amount > 0",
            name="ck_settlements_positive_amount"
        ),

        CheckConstraint(
            "paid_by <> paid_to",
            name="ck_settlements_different_members"
        ),

        ForeignKeyConstraint(
            ["paid_by", "group_id"],
            ["group_members.id", "group_members.group_id"],
            name="fk_settlement_sender"
        ),

        ForeignKeyConstraint(
            ["paid_to", "group_id"],
            ["group_members.id", "group_members.group_id"],
            name="fk_settlement_receiver"
        ),

        Index(
            "ix_settlements_group_date",
            "group_id",
            "settlement_date"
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

    paid_to: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    settlement_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    payment_mode: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    group = relationship(
        "ExpenseGroup",
        back_populates="settlements"
    )

    sender = relationship(
        "GroupMember",
        foreign_keys=[paid_by, group_id],
        viewonly=True
    )

    receiver = relationship(
        "GroupMember",
        foreign_keys=[paid_to, group_id],
        viewonly=True
    )
