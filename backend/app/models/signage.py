from datetime import datetime
import uuid

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, utcnow


class SignageDevice(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "signage_devices"

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False, index=True)
    room_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("rooms.id"), nullable=True, index=True)
    device_name: Mapped[str] = mapped_column(String(120), nullable=False)
    device_type: Mapped[str] = mapped_column(String(24), default="door_tablet", nullable=False)  # door_tablet|lobby_tv
    device_token: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(24), default="online", nullable=False)  # online|offline
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    battery_pct: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class SignageAnnouncement(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "signage_announcements"

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False, index=True)
    title_en: Mapped[str] = mapped_column(String(200), nullable=False)
    title_kh: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    body_en: Mapped[str] = mapped_column(Text, default="", nullable=False)
    body_kh: Mapped[str] = mapped_column(Text, default="", nullable=False)
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class SignageHeartbeat(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "signage_heartbeats"

    device_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("signage_devices.id", ondelete="CASCADE"), nullable=False, index=True)
    battery_pct: Mapped[int | None] = mapped_column(Integer, nullable=True)
    app_version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
