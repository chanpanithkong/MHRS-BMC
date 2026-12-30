from datetime import date, datetime
from decimal import Decimal
import uuid

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, VersionedMixin, utcnow


class Room(Base, UUIDPrimaryKeyMixin, TimestampMixin, VersionedMixin):
    __tablename__ = "rooms"

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False, index=True)
    parent_room_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("rooms.id"), nullable=True, index=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name_en: Mapped[str] = mapped_column(String(160), nullable=False)
    name_kh: Mapped[str] = mapped_column(String(160), nullable=False)
    floor: Mapped[str] = mapped_column(String(32), default="1F", nullable=False)
    room_type: Mapped[str] = mapped_column(String(32), default="meeting_room", nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, default=12, nullable=False)
    hourly_rate_usd: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("35.0000"), nullable=False)
    half_day_rate_usd: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("120.0000"), nullable=False)
    full_day_rate_usd: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("220.0000"), nullable=False)
    setup_buffer_mins: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    teardown_buffer_mins: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    ghost_release_eligible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    ghost_release_mins: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="available", nullable=False)
    qr_token: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    amenities_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    description_en: Mapped[str] = mapped_column(Text, default="", nullable=False)
    description_kh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class RoomLayout(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "room_layouts"

    room_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True)
    layout_type: Mapped[str] = mapped_column(String(32), nullable=False)  # boardroom|theater|classroom|banquet|u_shape
    max_capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    setup_mins_override: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notes: Mapped[str] = mapped_column(String(255), default="", nullable=False)


class RoomPhoto(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "room_photos"

    room_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    caption_en: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    caption_kh: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_cover: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class RoomStatusLog(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "room_status_logs"

    room_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True)
    previous_status: Mapped[str] = mapped_column(String(24), nullable=False)
    new_status: Mapped[str] = mapped_column(String(24), nullable=False)
    changed_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    reason: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class RoomMaintenanceBlock(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "room_maintenance_blocks"

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False, index=True)
    room_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    block_type: Mapped[str] = mapped_column(String(32), default="maintenance", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="scheduled", nullable=False)
    reason: Mapped[str] = mapped_column(String(255), default="", nullable=False)


class RoomPricingRule(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "room_pricing_rules"

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False, index=True)
    room_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("rooms.id", ondelete="CASCADE"), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    day_of_week_mask: Mapped[str] = mapped_column(String(32), default="1,2,3,4,5,6,7", nullable=False)
    multiplier: Mapped[Decimal] = mapped_column(Numeric(18, 8), default=Decimal("1.00000000"), nullable=False)
    effective_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
