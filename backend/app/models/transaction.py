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
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class Transaction(Base):
    __tablename__ = "transactions"

    __table_args__ = (
        CheckConstraint(
            "amount > 0 AND amount <> 'NaN'::numeric",
            name="ck_transactions_positive_amount",
        ),
        CheckConstraint(
            "transaction_type IN ('income', 'expense')",
            name="ck_transactions_type",
        ),
        CheckConstraint(
            "source IN ('manual', 'voice', 'receipt', 'upi', 'dataset')",
            name="ck_transactions_source",
        ),
        ForeignKeyConstraint(
            ["category_id", "user_id", "transaction_type"],
            ["categories.id", "categories.user_id",
             "categories.transaction_type"],
            name="fk_transaction_category_owner_type",
        ),
        UniqueConstraint(
            "user_id", "source", "external_id",
            name="uq_transaction_external_reference",
        ),
        UniqueConstraint(
            "id", "user_id",
            name="uq_transaction_owner",
        ),
        Index(
            "ix_transactions_user_date",
            "user_id", "transaction_date",
        ),
        Index(
            "ix_transactions_user_type",
            "user_id", "transaction_type",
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
        index=True,
    )

    transaction_type: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )

    transaction_date: Mapped[date] = mapped_column(
        Date, nullable=False
    )

    payment_mode: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )

    location: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    notes: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    source: Mapped[str] = mapped_column(
        String(30),
        default="manual",
        server_default="manual",
        nullable=False,
    )

    external_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user = relationship(
        "User", back_populates="transactions"
    )

    category = relationship(
        "Category",
        back_populates="transactions",
        viewonly=True,
    )