"""Split-Hall Redis Distributed Lock & Overlap Verification Service (BR-BKG-01, BR-RMH-01..03)."""

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import math
import uuid

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import conflict, unprocessable
from app.models.bookings import Booking, BookingLockEvent
from app.models.branches import Branch, BranchHoliday
from app.models.rooms import Room, RoomLayout, RoomMaintenanceBlock, RoomPricingRule

_IN_PROCESS_LOCKS: dict[str, asyncio.Lock] = {}


def _get_local_lock(key: str) -> asyncio.Lock:
    if key not in _IN_PROCESS_LOCKS:
        _IN_PROCESS_LOCKS[key] = asyncio.Lock()
    return _IN_PROCESS_LOCKS[key]


async def resolve_split_hall_family(db: AsyncSession, room: Room) -> list[uuid.UUID]:
    """Return sorted UUIDs for the target room plus its parent hall OR all child halls."""
    room_ids = {room.id}
    if room.parent_room_id:
        room_ids.add(room.parent_room_id)
    else:
        children = (
            await db.execute(select(Room.id).where(Room.parent_room_id == room.id))
        ).scalars().all()
        room_ids.update(children)
    return sorted(room_ids, key=lambda x: str(x))


@asynccontextmanager
async def acquire_split_hall_locks(room_ids: list[uuid.UUID], ttl_seconds: int = 10):
    """Acquire sorted Redis locks lock:room:{uuid} with automatic in-process fallback."""
    keys = [f"lock:room:{rid}" for rid in sorted(room_ids, key=lambda x: str(x))]
    redis_client = None
    acquired_redis_keys: list[str] = []
    local_locks: list[asyncio.Lock] = []
    token = uuid.uuid4().hex

    try:
        try:
            import redis.asyncio as aioredis

            redis_client = aioredis.from_url(settings.REDIS_URL, socket_connect_timeout=1.0, socket_timeout=1.0)
            for k in keys:
                ok = await redis_client.set(k, token, nx=True, ex=ttl_seconds)
                if not ok:
                    raise conflict("ROOM_CONFLICT_LOCKED", "Room or split hall is currently locked by another reservation")
                acquired_redis_keys.append(k)
        except Exception as exc:
            if getattr(exc, "status_code", None) == 409:
                raise
            # Graceful fallback to in-process asyncio locks when Redis is unavailable (e.g. unit tests)
            redis_client = None
            for k in keys:
                lk = _get_local_lock(k)
                await lk.acquire()
                local_locks.append(lk)
        yield keys
    finally:
        if redis_client and acquired_redis_keys:
            try:
                for k in acquired_redis_keys:
                    val = await redis_client.get(k)
                    if val and val.decode("utf-8", errors="ignore") == token:
                        await redis_client.delete(k)
                await redis_client.aclose()
            except Exception:
                pass
        for lk in reversed(local_locks):
            if lk.locked():
                lk.release()


async def validate_and_compute_booking_window(
    db: AsyncSession,
    *,
    room: Room,
    start_time: datetime,
    end_time: datetime,
    headcount: int,
    layout_type: str = "boardroom",
    exclude_booking_id: uuid.UUID | None = None,
) -> tuple[datetime, datetime, list[uuid.UUID]]:
    """Validate holiday, capacity, setup/teardown buffers and split-hall overlaps."""
    if end_time <= start_time:
        raise unprocessable("INVALID_TIME_RANGE", "end_time must be after start_time")

    # Holiday blackout check (BR-BRN-03)
    bdate = start_time.date()
    holiday = (
        await db.execute(
            select(BranchHoliday).where(
                BranchHoliday.holiday_date == bdate,
                BranchHoliday.is_closed.is_(True),
                or_(BranchHoliday.branch_id == room.branch_id, BranchHoliday.branch_id.is_(None)),
            )
        )
    ).scalar_one_or_none()
    if holiday:
        raise unprocessable("BRANCH_HOLIDAY_CLOSED", f"Branch is closed for holiday: {holiday.name_en}")

    # Layout capacity & setup buffer override (BR-RMH-02, BR-RMH-03)
    layout = (
        await db.execute(
            select(RoomLayout).where(RoomLayout.room_id == room.id, RoomLayout.layout_type == layout_type)
        )
    ).scalar_one_or_none()
    max_cap = layout.max_capacity if layout else room.capacity
    if headcount < 1 or headcount > max_cap:
        raise unprocessable(
            "CAPACITY_EXCEEDED",
            f"Headcount {headcount} exceeds maximum capacity ({max_cap}) for {room.name_en}",
        )

    setup_mins = room.setup_buffer_mins
    if layout and layout.setup_mins_override and layout.setup_mins_override > setup_mins:
        setup_mins = layout.setup_mins_override
    teardown_mins = room.teardown_buffer_mins

    eff_start = start_time - timedelta(minutes=setup_mins)
    eff_end = end_time + timedelta(minutes=teardown_mins)

    family_ids = await resolve_split_hall_family(db, room)

    # Check active overlapping bookings across target + parent/child halls
    overlap_q = select(Booking).where(
        Booking.room_id.in_(family_ids),
        Booking.status.in_(["pending", "confirmed", "checked_in"]),
        Booking.effective_block_start < eff_end,
        Booking.effective_block_end > eff_start,
    )
    if exclude_booking_id:
        overlap_q = overlap_q.where(Booking.id != exclude_booking_id)

    conflict_booking = (await db.execute(overlap_q.limit(1))).scalar_one_or_none()
    if conflict_booking:
        db.add(
            BookingLockEvent(
                branch_id=room.branch_id,
                room_id=room.id,
                locked_room_ids=[str(x) for x in family_ids],
                outcome="conflict",
                detail=f"Overlaps with {conflict_booking.booking_no}",
            )
        )
        await db.flush()
        raise conflict(
            "ROOM_CONFLICT_LOCKED",
            f"Time slot conflicts with existing reservation {conflict_booking.booking_no} (including split-hall & buffer locks)",
            {"conflicting_booking_no": conflict_booking.booking_no},
        )

    # Check scheduled/in-progress maintenance blocks
    maint = (
        await db.execute(
            select(RoomMaintenanceBlock).where(
                RoomMaintenanceBlock.room_id.in_(family_ids),
                RoomMaintenanceBlock.status.in_(["scheduled", "in_progress"]),
                RoomMaintenanceBlock.start_time < eff_end,
                RoomMaintenanceBlock.end_time > eff_start,
            ).limit(1)
        )
    ).scalar_one_or_none()
    if maint:
        raise conflict(
            "ROOM_CONFLICT_LOCKED",
            f"Room is blocked for scheduled maintenance ({maint.reason or maint.block_type})",
        )

    return eff_start, eff_end, family_ids


async def compute_room_fee_usd(
    db: AsyncSession,
    *,
    room: Room,
    slot_type: str,
    start_time: datetime,
    end_time: datetime,
) -> Decimal:
    """Backend-only room slot pricing with active room_pricing_rules multiplier (BR-BKG-02)."""
    duration_mins = max(60, int((end_time - start_time).total_seconds() // 60))
    if slot_type in ("morning", "afternoon", "evening"):
        base = Decimal(room.half_day_rate_usd)
    elif slot_type == "full_day":
        base = Decimal(room.full_day_rate_usd)
    else:
        hours = Decimal(math.ceil(duration_mins / 60))
        base = hours * Decimal(room.hourly_rate_usd)

    dow = str(start_time.isoweekday())  # 1=Mon .. 7=Sun
    bdate = start_time.date()
    rules = (
        await db.execute(
            select(RoomPricingRule).where(
                RoomPricingRule.branch_id == room.branch_id,
                RoomPricingRule.is_active.is_(True),
                or_(RoomPricingRule.room_id == room.id, RoomPricingRule.room_id.is_(None)),
            )
        )
    ).scalars().all()

    multiplier = Decimal("1.0")
    for r in rules:
        if r.effective_from and bdate < r.effective_from:
            continue
        if r.effective_to and bdate > r.effective_to:
            continue
        days = [d.strip() for d in r.day_of_week_mask.split(",") if d.strip()]
        if dow in days:
            multiplier = Decimal(r.multiplier)
            break

    return (base * multiplier).quantize(Decimal("0.01"))
