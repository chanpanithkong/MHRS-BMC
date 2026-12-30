from datetime import datetime
from decimal import Decimal
import uuid

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, VersionedMixin, utcnow


class Customer(Base, UUIDPrimaryKeyMixin, TimestampMixin, VersionedMixin):
    __tablename__ = "customers"

    branch_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=True, index=True)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    company_name: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    phone: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(160), default="", nullable=False, index=True)
    tax_id: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    preferred_locale: Mapped[str] = mapped_column(String(8), default="en", nullable=False)
    discount_pct: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    is_vip: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    telegram_user_id: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True, index=True)
    telegram_username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class CustomerContact(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "customer_contacts"

    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    role_title: Mapped[str] = mapped_column(String(120), default="Event Coordinator", nullable=False)
    phone: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    email: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class DigitalMeetingBrief(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "digital_meeting_briefs"

    booking_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("bookings.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    share_token: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    title_en: Mapped[str] = mapped_column(String(200), nullable=False)
    title_kh: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    agenda_en: Mapped[str] = mapped_column(Text, default="", nullable=False)
    agenda_kh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class CustomerFeedback(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "customer_feedback"

    booking_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("bookings.id", ondelete="CASCADE"), unique=True, nullable=False)
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("customers.id"), nullable=False)
    room_rating: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    catering_rating: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    av_rating: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    comments: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
