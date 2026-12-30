from datetime import datetime
from decimal import Decimal
import uuid

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, VersionedMixin, utcnow


class CateringItem(Base, UUIDPrimaryKeyMixin, TimestampMixin, VersionedMixin):
    __tablename__ = "catering_items"

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(32), default="coffee_break", nullable=False)  # coffee_break|snack|drink|lunch_box
    name_en: Mapped[str] = mapped_column(String(160), nullable=False)
    name_kh: Mapped[str] = mapped_column(String(160), nullable=False)
    description_en: Mapped[str] = mapped_column(Text, default="", nullable=False)
    description_kh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    unit: Mapped[str] = mapped_column(String(32), default="per_person", nullable=False)  # per_person|per_tray|per_bottle|per_cup
    unit_price_usd: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    min_qty: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    lead_time_mins: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    table_qr_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class CateringPackage(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "catering_packages"

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(160), nullable=False)
    name_kh: Mapped[str] = mapped_column(String(160), nullable=False)
    description_en: Mapped[str] = mapped_column(Text, default="", nullable=False)
    price_per_person_usd: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    min_headcount: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    lead_time_mins: Mapped[int] = mapped_column(Integer, default=120, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class CateringPackageItem(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "catering_package_items"

    package_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("catering_packages.id", ondelete="CASCADE"), nullable=False)
    catering_item_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("catering_items.id", ondelete="CASCADE"), nullable=False)
    qty_per_person: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("1.0000"), nullable=False)


class BookingCateringOrder(Base, UUIDPrimaryKeyMixin, TimestampMixin, VersionedMixin):
    __tablename__ = "booking_catering_orders"

    order_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False, index=True)
    booking_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("bookings.id"), nullable=True, index=True)
    room_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("rooms.id"), nullable=False, index=True)
    order_source: Mapped[str] = mapped_column(String(24), default="pre_order", nullable=False)  # pre_order|table_qr
    serve_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    headcount: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    dietary_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False, index=True)  # pending|preparing|delivered|cancelled
    payment_status: Mapped[str] = mapped_column(String(32), default="billed_to_booking", nullable=False)
    subtotal_usd: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    tax_usd: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    total_usd: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    pantry_alert_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancel_reason: Mapped[str] = mapped_column(Text, default="", nullable=False)


class BookingCateringItem(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "booking_catering_items"

    catering_order_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("booking_catering_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    catering_item_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("catering_items.id"), nullable=False)
    item_name_en: Mapped[str] = mapped_column(String(160), nullable=False)
    qty: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price_usd: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    line_total_usd: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)


class PantryPrepLog(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "pantry_prep_logs"

    catering_order_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("booking_catering_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    from_status: Mapped[str] = mapped_column(String(24), nullable=False)
    to_status: Mapped[str] = mapped_column(String(24), nullable=False)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
