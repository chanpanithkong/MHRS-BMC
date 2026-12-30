from datetime import datetime
import uuid

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, VersionedMixin, utcnow


class SlaPolicy(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "sla_policies"

    issue_type: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)  # av_issue|wifi|adapter|ac_light|catering_issue
    acknowledge_target_mins: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    resolve_target_mins: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    escalate_to_manager_mins: Mapped[int] = mapped_column(Integer, default=10, nullable=False)


class SupportTicket(Base, UUIDPrimaryKeyMixin, TimestampMixin, VersionedMixin):
    __tablename__ = "support_tickets"

    ticket_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False, index=True)
    room_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("rooms.id"), nullable=False, index=True)
    booking_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("bookings.id"), nullable=True, index=True)
    issue_type: Mapped[str] = mapped_column(String(32), nullable=False)  # av_issue|wifi|adapter|ac_light|catering_issue
    priority: Mapped[str] = mapped_column(String(16), default="high", nullable=False)
    source: Mapped[str] = mapped_column(String(24), default="table_qr", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="open", nullable=False, index=True)  # open|in_progress|resolved
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sla_breached: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    telegram_message_id: Mapped[str | None] = mapped_column(String(64), nullable=True)


class SupportTicketEvent(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "support_ticket_events"

    ticket_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("support_tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)  # created|acknowledged|assigned|resolved|escalated
    actor_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    actor_name: Mapped[str] = mapped_column(String(120), default="Guest (Table QR)", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class WifiQrScan(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "wifi_qr_scans"

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False, index=True)
    room_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("rooms.id"), nullable=False, index=True)
    user_agent: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    scanned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
