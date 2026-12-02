
import uuid

from sqlalchemy import (
    String,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
    Index,
    func
)

from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class Notification(Base):

    __tablename__ = "notifications"

    __table_args__ = (

        CheckConstraint(
            "notification_type IN "
            "('budget_alert', 'subscription_reminder', "
            "'anomaly_alert', 'savings_goal', "
            "'duplicate_transaction', 'group_expense', "
            "'prediction_insight', 'financial_wrapped', "
            "'system')",
            name="ck_notifications_type"
        ),

        CheckConstraint(
            "priority IN ('low', 'normal', 'high')",
            name="ck_notifications_priority"
        ),

        UniqueConstraint(
            "user_id",
            "deduplication_key",
            name="uq_notification_deduplication"
        ),

        Index(
            "ix_notifications_user_read",
            "user_id",
            "is_read"
        ),

        Index(
            "ix_notifications_user_date",
            "user_id",
            "created_at"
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

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    message: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    notification_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    priority: Mapped[str] = mapped_column(
        String(20),
        default="normal",
        server_default="normal",
        nullable=False
    )

    reference_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    reference_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True
    )

    action_url: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    deduplication_key: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    notification_data: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )

    is_read: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    read_at = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    user = relationship("User")
