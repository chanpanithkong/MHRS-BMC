"""Staff Reservations, Split-Hall Calendar, Check-In, Reschedule, Ghost-Release & BEO Router (M05)."""

from datetime import date, datetime, timezone
from decimal import Decimal
import uuid

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import Principal, require_permission
from app.core.exceptions import forbidden, not_found, unprocessable
from app.core.security import generate_secure_token
from app.models.bookings import (
    BeoDocument,
    Booking,
    BookingLockEvent,
    BookingReschedule,
    BookingStatusHistory,
)
from app.models.branches import Branch
from app.models.catering import BookingCateringOrder
from app.models.customers import Customer, DigitalMeetingBrief
from app.models.rooms import Room, RoomStatusLog
from app.services.billing_service import generate_unified_invoice
from app.services.booking_lock import (
    acquire_split_hall_locks,
    compute_room_fee_usd,
    resolve_split_hall_family,
    validate_and_compute_booking_window,
)
from app.services.ghost_release import run_ghost_release_sweep
from app.services.numbering_service import (
    get_default_tax_code,
    get_effective_exchange_rate,
    next_document_number,
    write_audit_log,
)
from app.services.pdf_service import build_pdf_document

router = APIRouter(prefix="/bookings", tags=["Reservations & BEO"])


class StaffBookingCreate(BaseModel):
    branch_id: uuid.UUID | None = None
    room_id: uuid.UUID
    customer_id: uuid.UUID
    event_title: str
    slot_type: str = "morning"
    start_time: datetime
    end_time: datetime
    headcount: int = 10
    layout_type: str = "boardroom"
    source_channel: str = "admin"
    auto_confirm: bool = True
    special_notes: str = ""


class RescheduleRequest(BaseModel):
    new_room_id: uuid.UUID | None = None
    new_start_time: datetime
    new_end_time: datetime
    reason: str = "Client reschedule"


class CancelRequest(BaseModel):
    reason: str


@router.get("")
async def list_bookings(
    status: str | None = None,
    room_id: uuid.UUID | None = None,
    principal: Principal = Depends(require_permission("bookings", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(Booking).order_by(desc(Booking.start_time)).limit(200)
    if principal.effective_branch_id:
        q = q.where(Booking.branch_id == principal.effective_branch_id)
    if status:
        q = q.where(Booking.status == status)
    if room_id:
        q = q.where(Booking.room_id == room_id)

    bookings = (await db.execute(q)).scalars().all()
    rooms = {r.id: r for r in (await db.execute(select(Room))).scalars().all()}
    customers = {c.id: c for c in (await db.execute(select(Customer))).scalars().all()}
    branches = {b.id: b for b in (await db.execute(select(Branch))).scalars().all()}

    return {
        "items": [
            {
                "id": str(b.id),
                "booking_no": b.booking_no,
                "branch_id": str(b.branch_id),
                "branch_code": branches[b.branch_id].code if b.branch_id in branches else "",
                "room_id": str(b.room_id),
                "room_name_en": rooms[b.room_id].name_en if b.room_id in rooms else "",
                "parent_room_id": str(rooms[b.room_id].parent_room_id) if b.room_id in rooms and rooms[b.room_id].parent_room_id else None,
                "customer_id": str(b.customer_id),
                "customer_name": customers[b.customer_id].full_name if b.customer_id in customers else "",
                "company_name": customers[b.customer_id].company_name if b.customer_id in customers else "",
                "event_title": b.event_title,
                "slot_type": b.slot_type,
                "layout_type": b.layout_type,
                "start_time": b.start_time.isoformat(),
                "end_time": b.end_time.isoformat(),
                "headcount": b.headcount,
                "status": b.status,
                "payment_status": b.payment_status,
                "source_channel": b.source_channel,
                "checkin_token": b.checkin_token,
                "checked_in_at": b.checked_in_at.isoformat() if b.checked_in_at else None,
                "room_fee_usd": float(b.room_fee_usd),
                "catering_fee_usd": float(b.catering_fee_usd),
                "equipment_fee_usd": float(b.equipment_fee_usd),
                "tax_usd": float(b.tax_usd),
                "total_usd": float(b.total_usd),
                "deposit_usd": float(b.deposit_usd),
                "total_khr": float(b.total_khr),
                "special_notes": b.special_notes,
            }
            for b in bookings
        ]
    }


@router.post("")
async def create_staff_booking(
    body: StaffBookingCreate,
    principal: Principal = Depends(require_permission("bookings", "create")),
    db: AsyncSession = Depends(get_db),
):
    room = (await db.execute(select(Room).where(Room.id == body.room_id, Room.is_active.is_(True)))).scalar_one_or_none()
    if not room:
        raise not_found("Room not found")
    if principal.effective_branch_id and room.branch_id != principal.effective_branch_id:
        raise forbidden("FORBIDDEN", "Cannot book a room outside your assigned branch")

    cust = (await db.execute(select(Customer).where(Customer.id == body.customer_id))).scalar_one_or_none()
    if not cust:
        raise not_found("Customer not found")

    family_ids = await resolve_split_hall_family(db, room)
    async with acquire_split_hall_locks(family_ids):
        eff_start, eff_end, locked_ids = await validate_and_compute_booking_window(
            db,
            room=room,
            start_time=body.start_time,
            end_time=body.end_time,
            headcount=body.headcount,
            layout_type=body.layout_type,
        )

        room_fee = await compute_room_fee_usd(
            db, room=room, slot_type=body.slot_type, start_time=body.start_time, end_time=body.end_time
        )
        ex_rate = await get_effective_exchange_rate(db, room.branch_id)
        _, tax_rate = await get_default_tax_code(db)
        discount = (room_fee * Decimal(cust.discount_pct) / Decimal("100")).quantize(Decimal("0.01"))
        taxable = max(Decimal("0.00"), room_fee - discount)
        tax_usd = (taxable * tax_rate / Decimal("100")).quantize(Decimal("0.01"))
        total_usd = (taxable + tax_usd).quantize(Decimal("0.01"))
        deposit_usd = (total_usd * Decimal(settings.DEFAULT_DEPOSIT_PCT) / Decimal("100")).quantize(Decimal("0.01"))
        total_khr = (total_usd * ex_rate).quantize(Decimal("1"))

        bkg_no = await next_document_number(db, "BKG")
        initial_status = "confirmed" if body.auto_confirm else "pending"
        booking = Booking(
            booking_no=bkg_no,
            branch_id=room.branch_id,
            room_id=room.id,
            customer_id=cust.id,
            layout_type=body.layout_type,
            event_title=body.event_title.strip(),
            slot_type=body.slot_type,
            start_time=body.start_time,
            end_time=body.end_time,
            effective_block_start=eff_start,
            effective_block_end=eff_end,
            headcount=body.headcount,
            status=initial_status,
            payment_status="unpaid",
            source_channel=body.source_channel,
            checkin_token=generate_secure_token(24),
            exchange_rate=ex_rate,
            room_fee_usd=room_fee,
            discount_usd=discount,
            tax_usd=tax_usd,
            total_usd=total_usd,
            deposit_usd=deposit_usd,
            total_khr=total_khr,
            special_notes=body.special_notes,
            created_by=principal.user.id,
        )
        db.add(booking)
        await db.flush()

        db.add(
            BookingLockEvent(
                branch_id=room.branch_id,
                room_id=room.id,
                locked_room_ids=[str(x) for x in locked_ids],
                outcome="acquired",
                detail=f"Staff booking {bkg_no} created",
            )
        )
        db.add(
            BookingStatusHistory(
                booking_id=booking.id,
                from_status="none",
                to_status=initial_status,
                changed_by=principal.user.id,
                reason="Created via Admin Console",
            )
        )
        db.add(
            DigitalMeetingBrief(
                booking_id=booking.id,
                share_token=generate_secure_token(24),
                title_en=booking.event_title,
                title_kh=booking.event_title,
                agenda_en=body.special_notes or "Event Schedule",
            )
        )

        inv = await generate_unified_invoice(db, booking)
        await write_audit_log(
            db,
            action="booking.create",
            entity_type="booking",
            entity_id=str(booking.id),
            branch_id=room.branch_id,
            actor_id=principal.user.id,
            actor_email=principal.user.email,
            after_json={"booking_no": bkg_no, "room": room.code, "total_usd": str(total_usd)},
        )
        await db.commit()

        return {
            "id": str(booking.id),
            "booking_no": booking.booking_no,
            "invoice_no": inv.invoice_no,
            "status": booking.status,
            "total_usd": float(booking.total_usd),
            "total_khr": float(booking.total_khr),
            "locked_room_ids": [str(x) for x in locked_ids],
        }


@router.post("/{booking_id}/confirm")
async def confirm_booking(
    booking_id: uuid.UUID,
    principal: Principal = Depends(require_permission("bookings", "process")),
    db: AsyncSession = Depends(get_db),
):
    b = (await db.execute(select(Booking).where(Booking.id == booking_id))).scalar_one_or_none()
    if not b:
        raise not_found("Booking not found")
    if b.status != "pending":
        raise unprocessable("INVALID_STATE", f"Cannot confirm booking in state {b.status}")
    b.status = "confirmed"
    db.add(BookingStatusHistory(booking_id=b.id, from_status="pending", to_status="confirmed", changed_by=principal.user.id))
    await db.commit()
    return {"id": str(b.id), "status": b.status}


@router.post("/{booking_id}/checkin")
async def checkin_booking(
    booking_id: uuid.UUID,
    principal: Principal = Depends(require_permission("bookings", "process")),
    db: AsyncSession = Depends(get_db),
):
    b = (await db.execute(select(Booking).where(Booking.id == booking_id))).scalar_one_or_none()
    if not b:
        raise not_found("Booking not found")
    if b.status not in ("confirmed", "pending"):
        raise unprocessable("INVALID_STATE", f"Cannot check in booking in state {b.status}")
    prev = b.status
    b.status = "checked_in"
    b.checked_in_at = datetime.now(timezone.utc)
    room = (await db.execute(select(Room).where(Room.id == b.room_id))).scalar_one()
    prev_r = room.status
    room.status = "occupied"
    db.add(RoomStatusLog(room_id=room.id, previous_status=prev_r, new_status="occupied", changed_by=principal.user.id, reason=f"Check-in {b.booking_no}"))
    db.add(BookingStatusHistory(booking_id=b.id, from_status=prev, to_status="checked_in", changed_by=principal.user.id))
    await db.commit()
    return {"id": str(b.id), "status": b.status, "room_status": room.status}


@router.post("/{booking_id}/complete")
async def complete_booking(
    booking_id: uuid.UUID,
    principal: Principal = Depends(require_permission("bookings", "process")),
    db: AsyncSession = Depends(get_db),
):
    b = (await db.execute(select(Booking).where(Booking.id == booking_id))).scalar_one_or_none()
    if not b:
        raise not_found("Booking not found")
    if b.status != "checked_in":
        raise unprocessable("INVALID_STATE", "Only checked-in bookings can be completed")
    b.status = "completed"
    b.completed_at = datetime.now(timezone.utc)
    room = (await db.execute(select(Room).where(Room.id == b.room_id))).scalar_one()
    prev_r = room.status
    room.status = "cleaning"
    db.add(RoomStatusLog(room_id=room.id, previous_status=prev_r, new_status="cleaning", changed_by=principal.user.id, reason=f"Completed {b.booking_no}"))
    db.add(BookingStatusHistory(booking_id=b.id, from_status="checked_in", to_status="completed", changed_by=principal.user.id))
    inv = await generate_unified_invoice(db, b)
    await db.commit()
    return {"id": str(b.id), "status": b.status, "room_status": room.status, "invoice_no": inv.invoice_no}


@router.post("/{booking_id}/reschedule")
async def reschedule_booking(
    booking_id: uuid.UUID,
    body: RescheduleRequest,
    principal: Principal = Depends(require_permission("bookings", "update")),
    db: AsyncSession = Depends(get_db),
):
    b = (await db.execute(select(Booking).where(Booking.id == booking_id))).scalar_one_or_none()
    if not b:
        raise not_found("Booking not found")
    target_room_id = body.new_room_id or b.room_id
    room = (await db.execute(select(Room).where(Room.id == target_room_id))).scalar_one_or_none()
    if not room:
        raise not_found("Target room not found")

    family_ids = await resolve_split_hall_family(db, room)
    async with acquire_split_hall_locks(family_ids):
        eff_start, eff_end, _ = await validate_and_compute_booking_window(
            db,
            room=room,
            start_time=body.new_start_time,
            end_time=body.new_end_time,
            headcount=b.headcount,
            layout_type=b.layout_type,
            exclude_booking_id=b.id,
        )
        new_fee = await compute_room_fee_usd(
            db, room=room, slot_type=b.slot_type, start_time=body.new_start_time, end_time=body.new_end_time
        )
        delta = (new_fee - Decimal(b.room_fee_usd)).quantize(Decimal("0.01"))
        db.add(
            BookingReschedule(
                booking_id=b.id,
                old_room_id=b.room_id,
                new_room_id=room.id,
                old_start_time=b.start_time,
                old_end_time=b.end_time,
                new_start_time=body.new_start_time,
                new_end_time=body.new_end_time,
                fee_delta_usd=delta,
                changed_by=principal.user.id,
                reason=body.reason,
            )
        )
        b.room_id = room.id
        b.start_time = body.new_start_time
        b.end_time = body.new_end_time
        b.effective_block_start = eff_start
        b.effective_block_end = eff_end
        b.room_fee_usd = new_fee
        await generate_unified_invoice(db, b)
        await db.commit()
        return {"id": str(b.id), "booking_no": b.booking_no, "fee_delta_usd": float(delta)}


@router.post("/{booking_id}/cancel")
async def cancel_booking(
    booking_id: uuid.UUID,
    body: CancelRequest,
    principal: Principal = Depends(require_permission("bookings", "cancel")),
    db: AsyncSession = Depends(get_db),
):
    b = (await db.execute(select(Booking).where(Booking.id == booking_id))).scalar_one_or_none()
    if not b:
        raise not_found("Booking not found")
    if b.status not in ("pending", "confirmed"):
        raise unprocessable("INVALID_STATE", f"Cannot cancel booking in state {b.status}")

    now = datetime.now(timezone.utc)
    start_aw = b.start_time if b.start_time.tzinfo else b.start_time.replace(tzinfo=timezone.utc)
    hours_before = (start_aw - now).total_seconds() / 3600.0
    if hours_before >= 48:
        refund_pct = 100
    elif hours_before >= 24:
        refund_pct = 50
    else:
        refund_pct = 0

    prev = b.status
    b.status = "cancelled"
    b.cancel_reason = body.reason
    db.add(BookingStatusHistory(booking_id=b.id, from_status=prev, to_status="cancelled", changed_by=principal.user.id, reason=body.reason))
    await db.commit()
    return {
        "id": str(b.id),
        "status": "cancelled",
        "refund_eligibility_pct": refund_pct,
    }


@router.post("/ghost-release/run")
async def trigger_ghost_release(
    principal: Principal = Depends(require_permission("bookings", "process")),
    db: AsyncSession = Depends(get_db),
):
    released = await run_ghost_release_sweep(db)
    await db.commit()
    return {"released_count": released}


@router.get("/beo/daily-pdf")
async def download_daily_beo_pdf(
    event_date: date | None = None,
    locale: str = Query(default="en"),
    principal: Principal = Depends(require_permission("bookings", "export")),
    db: AsyncSession = Depends(get_db),
):
    target_date = event_date or datetime.now(timezone.utc).date()
    q = select(Booking, Room).join(Room, Room.id == Booking.room_id).where(Booking.status != "cancelled")
    if principal.effective_branch_id:
        q = q.where(Booking.branch_id == principal.effective_branch_id)
    rows_db = (await db.execute(q.order_by(Booking.start_time).limit(50))).all()

    beo_no = await next_document_number(db, "BEO")
    db.add(
        BeoDocument(
            beo_no=beo_no,
            branch_id=principal.effective_branch_id or (rows_db[0][0].branch_id if rows_db else (await db.execute(select(Branch.id).limit(1))).scalar_one()),
            event_date=target_date,
            status="finalized",
            snapshot_json={"booking_count": len(rows_db)},
            created_by=principal.user.id,
        )
    )
    await db.commit()

    pdf_bytes = build_pdf_document(
        title=f"Daily Banquet Event Order ({beo_no})",
        subtitle=f"Event Date: {target_date.isoformat()} — Mekong Pavilion Venues",
        locale=locale,
        meta_rows=[("BEO Number", beo_no), ("Date", target_date.isoformat()), ("Total Events", str(len(rows_db)))],
        columns=["Booking", "Room", "Time", "Layout", "Pax", "Status", "Notes"],
        rows=[
            [
                b.booking_no,
                r.name_en,
                f"{b.start_time.strftime('%H:%M')}-{b.end_time.strftime('%H:%M')}",
                b.layout_type,
                str(b.headcount),
                b.status,
                (b.special_notes or "Standard setup")[:24],
            ]
            for b, r in rows_db
        ],
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{beo_no}.pdf"'},
    )
