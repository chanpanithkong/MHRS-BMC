"""15-Minute Ghost-Release Automation Service (BR-BKG-04, FR-034)."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.bookings import Booking, BookingStatusHistory
from app.models.branches import Branch
from app.models.rooms import Room
from app.models.system import ArqJobRun, Notification, NotificationDelivery


async def run_ghost_release_sweep(db: AsyncSession, now: datetime | None = None) -> int:
    """Release confirmed bookings on ghost-release-eligible rooms without check-in past ghost_release_mins."""
    current_time = now or datetime.now(timezone.utc)
    started = datetime.now(timezone.utc)

    rows = (
        await db.execute(
            select(Booking, Room)
            .join(Room, Room.id == Booking.room_id)
            .where(
                Booking.status == "confirmed",
                Booking.checked_in_at.is_(None),
                Room.ghost_release_eligible.is_(True),
            )
        )
    ).all()

    released_count = 0
    for booking, room in rows:
        start_dt = booking.start_time
        if start_dt.tzinfo is None:
            start_dt = start_dt.replace(tzinfo=timezone.utc)
        deadline = start_dt + timedelta(minutes=room.ghost_release_mins)
        if current_time >= deadline:
            booking.status = "auto_released"
            db.add(
                BookingStatusHistory(
                    booking_id=booking.id,
                    from_status="confirmed",
                    to_status="auto_released",
                    reason=f"Auto-released: no host check-in within {room.ghost_release_mins} minutes",
                )
            )
            branch = (await db.execute(select(Branch).where(Branch.id == booking.branch_id))).scalar_one_or_none()
            target = (branch.telegram_booking_group_id if branch and branch.telegram_booking_group_id else "branch-booking-group")
            db.add(
                NotificationDelivery(
                    branch_id=booking.branch_id,
                    channel="telegram",
                    target=target,
                    template_code="GHOST_RELEASE",
                    payload_text=f"Booking {booking.booking_no} ({room.name_en}) auto-released after {room.ghost_release_mins}m no-show.",
                    status="sent",
                )
            )
            db.add(
                Notification(
                    branch_id=booking.branch_id,
                    category="booking",
                    title=f"Ghost-Released: {booking.booking_no}",
                    message=f"{room.name_en} released automatically after {room.ghost_release_mins} min without check-in.",
                    link_url="/bookings",
                )
            )
            released_count += 1

    db.add(
        ArqJobRun(
            job_name="ghost_release_sweep",
            status="completed",
            affected_count=released_count,
            detail=f"Released {released_count} unchecked-in bookings",
            started_at=started,
            finished_at=datetime.now(timezone.utc),
        )
    )
    await db.flush()
    return released_count
