from datetime import datetime
from decimal import Decimal
import uuid

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, VersionedMixin, utcnow


class EquipmentItem(Base, UUIDPrimaryKeyMixin, TimestampMixin, VersionedMixin):
    __tablename__ = "equipment_items"

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(32), default="av", nullable=False)  # av|adapter|video_conf|misc
    name_en: Mapped[str] = mapped_column(String(160), nullable=False)
    name_kh: Mapped[str] = mapped_column(String(160), nullable=False)
    is_fixed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    total_qty: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    hourly_fee_usd: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    requires_it_check: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class RoomFixedEquipment(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "room_fixed_equipment"

    room_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True)
    equipment_item_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("equipment_items.id", ondelete="CASCADE"), nullable=False)
    qty: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    notes: Mapped[str] = mapped_column(String(200), default="", nullable=False)


class BookingEquipment(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "booking_equipment"

    booking_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, index=True)
    equipment_item_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("equipment_items.id"), nullable=False)
    qty: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    billable_hours: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("1.0000"), nullable=False)
    hourly_fee_usd: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)
    fee_usd: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0.0000"), nullable=False)


class EquipmentChecklist(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "equipment_checklists"

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False, index=True)
    booking_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, index=True)
    room_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("rooms.id"), nullable=False)
    scheduled_check_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False)  # pending|verified|issue_flagged
    verified_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    alert_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


class EquipmentMaintenanceLog(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "equipment_maintenance_logs"

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False, index=True)
    equipment_item_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("equipment_items.id", ondelete="CASCADE"), nullable=False, index=True)
    qty_unavailable: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="open", nullable=False)  # open|resolved
    issue_description: Mapped[str] = mapped_column(Text, nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
