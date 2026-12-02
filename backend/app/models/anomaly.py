import uuid

from sqlalchemy import (
    String,
    Text,
    Float,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    CheckConstraint,
    UniqueConstraint,
    Index,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class Anomaly(Base):
    __tablename__ = "anomalies"

    __table_args__ = (
        CheckConstraint(
            "severity IN ('low', 'medium', 'high')",
            name="ck_anomalies_severity",
        ),
        CheckConstraint(
            "status IN ('pending', 'reviewed', 'dismissed', 'confirmed')",
            name="ck_anomalies_status",
        ),
        ForeignKeyConstraint(
            ["transaction_id", "user_id"],
            ["transactions.id", "transactions.user_id"],
            name="fk_anomaly_transaction_owner",
            ondelete="CASCADE",
        ),
        UniqueConstraint(
            "transaction_id", "anomaly_type", "model_version",
            name="uq_transaction_anomaly",
        ),
        Index(
            "ix_anomalies_user_detected",
            "user_id", "detected_at",
        ),
        Index(
            "ix_anomalies_user_status",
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

    transaction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
    )

    anomaly_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    anomaly_score: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    severity: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    reason: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    detection_details = mapped_column(
        JSONB, nullable=True
    )

    model_name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    model_version: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        server_default="pending",
        nullable=False,
    )

    user_feedback: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    detected_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    reviewed_at = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user = relationship("User")

    transaction = relationship(
        "Transaction", viewonly=True
    )