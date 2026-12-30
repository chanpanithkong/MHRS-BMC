from datetime import date, datetime, time
from decimal import Decimal
import uuid

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Numeric, String, Text, Time, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, VersionedMixin, utcnow


class Branch(Base, UUIDPrimaryKeyMixin, TimestampMixin, VersionedMixin):
    __tablename__ = "branches"

    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name_en: Mapped[str] = mapped_column(String(160), nullable=False)
    name_kh: Mapped[str] = mapped_column(String(160), nullable=False)
    address_en: Mapped[str] = mapped_column(Text, default="", nullable=False)
    address_kh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    phone: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    email: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    map_url: Mapped[str] = mapped_column(Text, default="", nullable=False)
    parking_info_en: Mapped[str] = mapped_column(Text, default="", nullable=False)
    parking_info_kh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    open_time: Mapped[time] = mapped_column(Time, default=time(7, 0), nullable=False)
    close_time: Mapped[time] = mapped_column(Time, default=time(22, 0), nullable=False)
    exchange_rate_override: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    wifi_ssid: Mapped[str] = mapped_column(String(120), default="MekongPavilion-Guest", nullable=False)
    wifi_password: Mapped[str] = mapped_column(String(120), default="Mekong2026!", nullable=False)
    telegram_booking_group_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    telegram_pantry_group_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    telegram_it_group_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class BranchHoliday(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "branch_holidays"

    branch_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=True, index=True)
    holiday_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    name_en: Mapped[str] = mapped_column(String(160), nullable=False)
    name_kh: Mapped[str] = mapped_column(String(160), nullable=False)
    is_closed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class BranchOperatingOverride(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "branch_operating_overrides"

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False, index=True)
    override_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    open_time: Mapped[time] = mapped_column(Time, nullable=False)
    close_time: Mapped[time] = mapped_column(Time, nullable=False)
    reason: Mapped[str] = mapped_column(String(255), default="", nullable=False)


class BranchWifiRotation(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "branch_wifi_rotations"

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False, index=True)
    previous_ssid: Mapped[str] = mapped_column(String(120), nullable=False)
    new_ssid: Mapped[str] = mapped_column(String(120), nullable=False)
    rotated_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    reason: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    rotated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
