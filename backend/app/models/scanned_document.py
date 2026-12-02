import uuid
from decimal import Decimal

from sqlalchemy import (
    String,
    Text,
    Numeric,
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


class ScannedDocument(Base):
    __tablename__ = "scanned_documents"

    __table_args__ = (
        CheckConstraint(
            "document_type IN ('receipt', 'upi')",
            name="ck_scanned_documents_type",
        ),
        CheckConstraint(
            "status IN ('pending', 'processing', 'extracted', "
            "'confirmed', 'failed', 'rejected')",
            name="ck_scanned_documents_status",
        ),
        CheckConstraint(
            "confidence_score IS NULL OR "
            "(confidence_score >= 0 AND confidence_score <= 100)",
            name="ck_scanned_documents_confidence",
        ),
        ForeignKeyConstraint(
            ["transaction_id", "user_id"],
            ["transactions.id", "transactions.user_id"],
            name="fk_scanned_document_transaction_owner",
            ondelete="CASCADE",
        ),
        Index(
            "ix_scanned_documents_user_hash",
            "user_id", "file_hash",
        ),
        Index(
            "ix_scanned_documents_user_status",
            "user_id", "status",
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

    transaction_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=True,
    )

    document_type: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    original_filename: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    file_hash: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )

    extracted_text: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    extracted_data = mapped_column(
        JSONB, nullable=True
    )

    confidence_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        server_default="pending",
        nullable=False,
    )

    error_message: Mapped[str | None] = mapped_column(
        Text, nullable=True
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

    user = relationship("User")

    transaction = relationship(
        "Transaction", viewonly=True
    )