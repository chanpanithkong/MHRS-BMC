"""Remaining SRS Endpoints across M02, M03, M04, M05, M06, M07, M08, M11, M14."""

from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
import uuid

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import Principal, require_permission
from app.core.exceptions import bad_request, conflict, not_found, unprocessable
from app.models.billing import Invoice, Payment
from app.models.bookings import Booking, BookingAttendee
from app.models.branches import Branch, BranchHoliday, BranchOperatingOverride
from app.models.catering import CateringPackage
from app.models.customers import Customer, CustomerContact, CustomerFeedback
from app.models.equipment import EquipmentItem, EquipmentMaintenanceLog, RoomFixedEquipment
from app.models.rooms import Room, RoomLayout, RoomMaintenanceBlock, RoomPhoto, RoomPricingRule
from app.models.support import SlaPolicy
from app.models.system import (
    ArqJobRun,
    ExchangeRate,
    NotificationDelivery,
    NotificationTemplate,
    TaxCode,
)
from app.services.numbering_service import write_audit_log
from app.services.pdf_service import build_pdf_document
from app.services.telegram_service import send_telegram_message

router = APIRouter(tags=["SRS Extended Operations"])


# ── M02 BRANCH HOLIDAYS, OVERRIDES, TEST PING & DEACTIVATION GUARD ──────────────
class HolidayCreate(BaseModel):
    branch_id: uuid.UUID | None = None
    holiday_date: date
    name_en: str
    name_kh: str = ""
    is_closed: bool = True


class OverrideCreate(BaseModel):
    branch_id: uuid.UUID | None = None
    override_date: date
    open_time: time
    close_time: time
    reason: str = ""


@router.get("/branches/holidays")
async def list_holidays(
    principal: Principal = Depends(require_permission("branches", "view")),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(select(BranchHoliday).order_by(BranchHoliday.holiday_date))).scalars().all()
    return {
        "items": [
            {
                "id": str(h.id),
                "branch_id": str(h.branch_id) if h.branch_id else None,
                "holiday_date": h.holiday_date.isoformat(),
                "name_en": h.name_en,
                "name_kh": h.name_kh,
                "is_closed": h.is_closed,
            }
            for h in rows
        ]
    }


@router.post("/branches/holidays")
async def create_holiday(
    body: HolidayCreate,
    principal: Principal = Depends(require_permission("branches", "update")),
    db: AsyncSession = Depends(get_db),
):
    h = BranchHoliday(
        branch_id=body.branch_id if principal.is_hq_admin else principal.effective_branch_id,
        holiday_date=body.holiday_date,
        name_en=body.name_en,
        name_kh=body.name_kh or body.name_en,
        is_closed=body.is_closed,
    )
    db.add(h)
    await db.commit()
    return {"id": str(h.id), "holiday_date": h.holiday_date.isoformat()}


@router.delete("/branches/holidays/{holiday_id}")
async def delete_holiday(
    holiday_id: uuid.UUID,
    principal: Principal = Depends(require_permission("branches", "update")),
    db: AsyncSession = Depends(get_db),
):
    h = (await db.execute(select(BranchHoliday).where(BranchHoliday.id == holiday_id))).scalar_one_or_none()
    if not h:
        raise not_found("Holiday not found")
    await db.delete(h)
    await db.commit()
    return {"deleted": True}


@router.get("/branches/overrides")
async def list_operating_overrides(
    principal: Principal = Depends(require_permission("branches", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(BranchOperatingOverride).order_by(BranchOperatingOverride.override_date)
    if principal.effective_branch_id:
        q = q.where(BranchOperatingOverride.branch_id == principal.effective_branch_id)
    rows = (await db.execute(q)).scalars().all()
    return {
        "items": [
            {
                "id": str(o.id),
                "branch_id": str(o.branch_id),
                "override_date": o.override_date.isoformat(),
                "open_time": o.open_time.strftime("%H:%M"),
                "close_time": o.close_time.strftime("%H:%M"),
                "reason": o.reason,
            }
            for o in rows
        ]
    }


@router.post("/branches/overrides")
async def create_operating_override(
    body: OverrideCreate,
    principal: Principal = Depends(require_permission("branches", "update")),
    db: AsyncSession = Depends(get_db),
):
    bid = principal.effective_branch_id or body.branch_id or (await db.execute(select(Branch.id).limit(1))).scalar_one()
    o = BranchOperatingOverride(
        branch_id=bid,
        override_date=body.override_date,
        open_time=body.open_time,
        close_time=body.close_time,
        reason=body.reason,
    )
    db.add(o)
    await db.commit()
    return {"id": str(o.id)}


@router.post("/branches/{branch_id}/test-telegram")
async def test_branch_telegram(
    branch_id: uuid.UUID,
    principal: Principal = Depends(require_permission("branches", "update")),
    db: AsyncSession = Depends(get_db),
):
    br = (await db.execute(select(Branch).where(Branch.id == branch_id))).scalar_one_or_none()
    if not br:
        raise not_found("Branch not found")
    target = br.telegram_booking_group_id or "branch-booking-group"
    ok, err = await send_telegram_message(target, f"EMRS Test Ping for {br.name_en} ({br.code})")
    db.add(
        NotificationDelivery(
            branch_id=br.id,
            channel="telegram",
            target=target,
            template_code="TEST_PING",
            payload_text=f"Test ping for {br.name_en}",
            status="sent" if ok else "failed",
            error_message=err,
        )
    )
    await db.commit()
    return {"ok": ok, "target": target, "detail": err or "sent"}


@router.post("/branches/{branch_id}/deactivate")
async def deactivate_branch(
    branch_id: uuid.UUID,
    reason: str = Query(..., min_length=3),
    principal: Principal = Depends(require_permission("branches", "delete")),
    db: AsyncSession = Depends(get_db),
):
    br = (await db.execute(select(Branch).where(Branch.id == branch_id))).scalar_one_or_none()
    if not br:
        raise not_found("Branch not found")
    now = datetime.now(timezone.utc)
    future_b = (
        await db.execute(
            select(Booking).where(
                Booking.branch_id == br.id,
                Booking.status.in_(["pending", "confirmed", "checked_in"]),
                Booking.end_time > now,
            ).limit(1)
        )
    ).scalar_one_or_none()
    if future_b:
        raise conflict("BRANCH_HAS_ACTIVE_BOOKINGS", f"Cannot deactivate branch with active booking {future_b.booking_no}")
    br.is_active = False
    await write_audit_log(db, action="branch.deactivate", entity_type="branch", entity_id=str(br.id), actor_id=principal.user.id, after_json={"reason": reason})
    await db.commit()
    return {"id": str(br.id), "is_active": False}


# ── M03 ROOM LAYOUTS, PHOTOS, MAINTENANCE BLOCKS, PRICING RULES & QR CARD PDF ───
class LayoutCreate(BaseModel):
    layout_type: str
    max_capacity: int
    setup_mins_override: int | None = None
    notes: str = ""


class MaintenanceBlockCreate(BaseModel):
    room_id: uuid.UUID
    start_time: datetime
    end_time: datetime
    block_type: str = "maintenance"
    reason: str = ""


class PricingRuleCreate(BaseModel):
    branch_id: uuid.UUID | None = None
    room_id: uuid.UUID | None = None
    name: str
    day_of_week_mask: str = "6,7"
    multiplier: Decimal = Decimal("1.15")
    effective_from: date | None = None
    effective_to: date | None = None


@router.get("/rooms/{room_id}/layouts")
async def list_room_layouts(
    room_id: uuid.UUID,
    principal: Principal = Depends(require_permission("rooms", "view")),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(select(RoomLayout).where(RoomLayout.room_id == room_id))).scalars().all()
    return {
        "items": [
            {
                "id": str(l.id),
                "layout_type": l.layout_type,
                "max_capacity": l.max_capacity,
                "setup_mins_override": l.setup_mins_override,
                "notes": l.notes,
            }
            for l in rows
        ]
    }


@router.post("/rooms/{room_id}/layouts")
async def create_room_layout(
    room_id: uuid.UUID,
    body: LayoutCreate,
    principal: Principal = Depends(require_permission("rooms", "update")),
    db: AsyncSession = Depends(get_db),
):
    l = RoomLayout(
        room_id=room_id,
        layout_type=body.layout_type,
        max_capacity=body.max_capacity,
        setup_mins_override=body.setup_mins_override,
        notes=body.notes,
    )
    db.add(l)
    await db.commit()
    return {"id": str(l.id), "layout_type": l.layout_type}


@router.get("/rooms/maintenance-blocks")
async def list_maintenance_blocks(
    principal: Principal = Depends(require_permission("rooms", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(RoomMaintenanceBlock).order_by(desc(RoomMaintenanceBlock.start_time)).limit(100)
    if principal.effective_branch_id:
        q = q.where(RoomMaintenanceBlock.branch_id == principal.effective_branch_id)
    blocks = (await db.execute(q)).scalars().all()
    rooms = {r.id: r for r in (await db.execute(select(Room))).scalars().all()}
    return {
        "items": [
            {
                "id": str(m.id),
                "room_id": str(m.room_id),
                "room_name_en": rooms[m.room_id].name_en if m.room_id in rooms else "",
                "start_time": m.start_time.isoformat(),
                "end_time": m.end_time.isoformat(),
                "block_type": m.block_type,
                "status": m.status,
                "reason": m.reason,
            }
            for m in blocks
        ]
    }


@router.post("/rooms/maintenance-blocks")
async def create_maintenance_block(
    body: MaintenanceBlockCreate,
    principal: Principal = Depends(require_permission("rooms", "update")),
    db: AsyncSession = Depends(get_db),
):
    rm = (await db.execute(select(Room).where(Room.id == body.room_id))).scalar_one_or_none()
    if not rm:
        raise not_found("Room not found")
    if body.end_time <= body.start_time:
        raise unprocessable("INVALID_TIME_RANGE", "end_time must be after start_time")
    blk = RoomMaintenanceBlock(
        branch_id=rm.branch_id,
        room_id=rm.id,
        start_time=body.start_time,
        end_time=body.end_time,
        block_type=body.block_type,
        status="scheduled",
        reason=body.reason,
    )
    db.add(blk)
    await db.commit()
    return {"id": str(blk.id), "status": blk.status}


@router.post("/rooms/maintenance-blocks/{block_id}/status")
async def update_maintenance_status(
    block_id: uuid.UUID,
    status: str = Query(..., pattern="^(in_progress|completed|cancelled)$"),
    principal: Principal = Depends(require_permission("rooms", "update")),
    db: AsyncSession = Depends(get_db),
):
    blk = (await db.execute(select(RoomMaintenanceBlock).where(RoomMaintenanceBlock.id == block_id))).scalar_one_or_none()
    if not blk:
        raise not_found("Maintenance block not found")
    blk.status = status
    await db.commit()
    return {"id": str(blk.id), "status": blk.status}


@router.get("/rooms/pricing-rules")
async def list_pricing_rules(
    principal: Principal = Depends(require_permission("rooms", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(RoomPricingRule).order_by(RoomPricingRule.name)
    if principal.effective_branch_id:
        q = q.where(RoomPricingRule.branch_id == principal.effective_branch_id)
    rows = (await db.execute(q)).scalars().all()
    return {
        "items": [
            {
                "id": str(r.id),
                "name": r.name,
                "room_id": str(r.room_id) if r.room_id else None,
                "day_of_week_mask": r.day_of_week_mask,
                "multiplier": float(r.multiplier),
                "is_active": r.is_active,
            }
            for r in rows
        ]
    }


@router.post("/rooms/pricing-rules")
async def create_pricing_rule(
    body: PricingRuleCreate,
    principal: Principal = Depends(require_permission("rooms", "update")),
    db: AsyncSession = Depends(get_db),
):
    bid = principal.effective_branch_id or body.branch_id or (await db.execute(select(Branch.id).limit(1))).scalar_one()
    rule = RoomPricingRule(
        branch_id=bid,
        room_id=body.room_id,
        name=body.name,
        day_of_week_mask=body.day_of_week_mask,
        multiplier=body.multiplier,
        effective_from=body.effective_from,
        effective_to=body.effective_to,
    )
    db.add(rule)
    await db.commit()
    return {"id": str(rule.id), "name": rule.name}


@router.get("/rooms/{room_id}/qr-card-pdf")
async def download_room_qr_card_pdf(
    room_id: uuid.UUID,
    locale: str = Query(default="en"),
    principal: Principal = Depends(require_permission("rooms", "view")),
    db: AsyncSession = Depends(get_db),
):
    """Printable Table QR Tent Card PDF (FR-019, Appendix K)."""
    rm = (await db.execute(select(Room).where(Room.id == room_id))).scalar_one_or_none()
    if not rm:
        raise not_found("Room not found")
    br = (await db.execute(select(Branch).where(Branch.id == rm.branch_id))).scalar_one()
    pdf_bytes = build_pdf_document(
        title=f"In-Room Table QR Concierge — {rm.name_en}",
        subtitle=f"{br.name_en} ({rm.floor}) — Scan for Guest Wi-Fi, Instant Snacks & 1-Tap Tech Help",
        locale=locale,
        meta_rows=[
            ("Room Code", rm.code),
            ("Room Name", f"{rm.name_en} / {rm.name_kh}"),
            ("Capacity", f"{rm.capacity} guests"),
            ("Table QR URL", f"http://localhost:8080/en/room/{rm.qr_token}"),
            ("Guest Wi-Fi SSID", br.wifi_ssid),
        ],
        columns=["Tab", "Guest Service", "SLA / Lead Time"],
        rows=[
            ["1. Wi-Fi & Info", "Instant Guest Wi-Fi QR & Active Meeting Info", "Instant"],
            ["2. Order Snacks", "Mid-meeting coffee, water & pastries to pantry", "5–15 mins"],
            ["3. Tech Help", "1-tap IT AV / Wi-Fi / Adapter / AC Telegram alert", "3–5 min ACK"],
        ],
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="table-qr-{rm.code}.pdf"'},
    )


# ── M04 CUSTOMER CONTACTS, STATEMENT & FEEDBACK ─────────────────────────────────
class ContactCreate(BaseModel):
    full_name: str
    role_title: str = "Event Coordinator"
    phone: str = ""
    email: str = ""
    is_primary: bool = False


class FeedbackCreate(BaseModel):
    booking_id: uuid.UUID
    room_rating: int = 5
    catering_rating: int = 5
    av_rating: int = 5
    comments: str = ""


@router.get("/customers/{customer_id}/statement")
async def customer_statement(
    customer_id: uuid.UUID,
    principal: Principal = Depends(require_permission("customers", "view")),
    db: AsyncSession = Depends(get_db),
):
    cust = (await db.execute(select(Customer).where(Customer.id == customer_id))).scalar_one_or_none()
    if not cust:
        raise not_found("Customer not found")
    contacts = (await db.execute(select(CustomerContact).where(CustomerContact.customer_id == customer_id))).scalars().all()
    bkgs = (await db.execute(select(Booking).where(Booking.customer_id == customer_id).order_by(desc(Booking.start_time)).limit(30))).scalars().all()
    invs = (await db.execute(select(Invoice).where(Invoice.customer_id == customer_id).order_by(desc(Invoice.issued_at)).limit(30))).scalars().all()
    return {
        "customer": {
            "id": str(cust.id),
            "full_name": cust.full_name,
            "company_name": cust.company_name,
            "phone": cust.phone,
            "email": cust.email,
            "tax_id": cust.tax_id,
            "discount_pct": float(cust.discount_pct),
            "is_vip": cust.is_vip,
        },
        "contacts": [{"id": str(c.id), "full_name": c.full_name, "role_title": c.role_title, "phone": c.phone, "email": c.email} for c in contacts],
        "bookings": [{"booking_no": b.booking_no, "event_title": b.event_title, "start_time": b.start_time.isoformat(), "status": b.status, "total_usd": float(b.total_usd)} for b in bkgs],
        "invoices": [{"invoice_no": i.invoice_no, "total_usd": float(i.total_usd), "paid_usd": float(i.paid_usd), "balance_usd": float(i.balance_usd), "status": i.status} for i in invs],
    }


@router.post("/customers/{customer_id}/contacts")
async def add_customer_contact(
    customer_id: uuid.UUID,
    body: ContactCreate,
    principal: Principal = Depends(require_permission("customers", "update")),
    db: AsyncSession = Depends(get_db),
):
    cc = CustomerContact(
        customer_id=customer_id,
        full_name=body.full_name,
        role_title=body.role_title,
        phone=body.phone,
        email=body.email,
        is_primary=body.is_primary,
    )
    db.add(cc)
    await db.commit()
    return {"id": str(cc.id), "full_name": cc.full_name}


@router.post("/customers/feedback")
async def submit_feedback(
    body: FeedbackCreate,
    db: AsyncSession = Depends(get_db),
):
    bkg = (await db.execute(select(Booking).where(Booking.id == body.booking_id))).scalar_one_or_none()
    if not bkg:
        raise not_found("Booking not found")
    fb = CustomerFeedback(
        booking_id=bkg.id,
        customer_id=bkg.customer_id,
        room_rating=max(1, min(5, body.room_rating)),
        catering_rating=max(1, min(5, body.catering_rating)),
        av_rating=max(1, min(5, body.av_rating)),
        comments=body.comments,
    )
    db.add(fb)
    await db.commit()
    return {"id": str(fb.id), "saved": True}


# ── M05 SPLIT-HALL CALENDAR GRID & ATTENDEE ROSTER ──────────────────────────────
class AttendeeCreate(BaseModel):
    full_name: str
    email: str = ""
    phone: str = ""
    dietary_note: str = ""


@router.get("/bookings/calendar")
async def bookings_calendar_grid(
    target_date: date | None = None,
    principal: Principal = Depends(require_permission("bookings", "view")),
    db: AsyncSession = Depends(get_db),
):
    """Visual Split-Hall Calendar Grid returning rooms, parent/child locks and slot blocks (FR-038)."""
    day = target_date or datetime.now(timezone.utc).date()
    rq = select(Room).where(Room.is_active.is_(True)).order_by(Room.code)
    bq = select(Booking).where(Booking.status.in_(["pending", "confirmed", "checked_in"]))
    if principal.effective_branch_id:
        rq = rq.where(Room.branch_id == principal.effective_branch_id)
        bq = bq.where(Booking.branch_id == principal.effective_branch_id)

    rooms = (await db.execute(rq)).scalars().all()
    all_bkgs = (await db.execute(bq)).scalars().all()
    day_bkgs = [b for b in all_bkgs if b.start_time.date() == day]

    slots = ["morning", "afternoon", "evening", "full_day"]
    grid = []
    for r in rooms:
        row_slots: dict[str, dict] = {}
        for sl in slots:
            direct = next((b for b in day_bkgs if b.room_id == r.id and (b.slot_type == sl or b.slot_type == "full_day")), None)
            if direct:
                row_slots[sl] = {
                    "state": "booked",
                    "booking_id": str(direct.id),
                    "booking_no": direct.booking_no,
                    "event_title": direct.event_title,
                    "status": direct.status,
                }
            else:
                # Check parent/child split-hall mutual exclusion lock
                locked_by = None
                if r.parent_room_id:
                    locked_by = next((b for b in day_bkgs if b.room_id == r.parent_room_id and (b.slot_type == sl or b.slot_type == "full_day")), None)
                else:
                    child_ids = {x.id for x in rooms if x.parent_room_id == r.id}
                    if child_ids:
                        locked_by = next((b for b in day_bkgs if b.room_id in child_ids and (b.slot_type == sl or b.slot_type == "full_day")), None)
                if locked_by:
                    row_slots[sl] = {
                        "state": "split_locked",
                        "booking_no": locked_by.booking_no,
                        "event_title": f"Locked by {locked_by.booking_no}",
                    }
                else:
                    row_slots[sl] = {"state": "available"}
        grid.append(
            {
                "room_id": str(r.id),
                "code": r.code,
                "name_en": r.name_en,
                "capacity": r.capacity,
                "parent_room_id": str(r.parent_room_id) if r.parent_room_id else None,
                "slots": row_slots,
            }
        )
    return {"date": day.isoformat(), "slots": slots, "rows": grid}


@router.get("/bookings/{booking_id}/attendees")
async def list_booking_attendees(
    booking_id: uuid.UUID,
    principal: Principal = Depends(require_permission("bookings", "view")),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(select(BookingAttendee).where(BookingAttendee.booking_id == booking_id))).scalars().all()
    return {
        "items": [
            {
                "id": str(a.id),
                "full_name": a.full_name,
                "email": a.email,
                "phone": a.phone,
                "dietary_note": a.dietary_note,
                "checked_in": a.checked_in,
                "checked_in_at": a.checked_in_at.isoformat() if a.checked_in_at else None,
            }
            for a in rows
        ]
    }


@router.post("/bookings/{booking_id}/attendees")
async def add_booking_attendee(
    booking_id: uuid.UUID,
    body: AttendeeCreate,
    principal: Principal = Depends(require_permission("bookings", "update")),
    db: AsyncSession = Depends(get_db),
):
    att = BookingAttendee(
        booking_id=booking_id,
        full_name=body.full_name,
        email=body.email,
        phone=body.phone,
        dietary_note=body.dietary_note,
    )
    db.add(att)
    await db.commit()
    return {"id": str(att.id), "full_name": att.full_name}


@router.post("/bookings/attendees/{attendee_id}/checkin")
async def checkin_attendee(
    attendee_id: uuid.UUID,
    principal: Principal = Depends(require_permission("bookings", "process")),
    db: AsyncSession = Depends(get_db),
):
    att = (await db.execute(select(BookingAttendee).where(BookingAttendee.id == attendee_id))).scalar_one_or_none()
    if not att:
        raise not_found("Attendee not found")
    att.checked_in = True
    att.checked_in_at = datetime.now(timezone.utc)
    await db.commit()
    return {"id": str(att.id), "checked_in": True}


# ── M06 CATERING PACKAGES & M07 EQUIPMENT MAINTENANCE ───────────────────────────
class CateringPackageCreate(BaseModel):
    code: str
    name_en: str
    name_kh: str = ""
    description_en: str = ""
    price_per_person_usd: Decimal
    min_headcount: int = 10
    lead_time_mins: int = 120


class EquipmentMaintCreate(BaseModel):
    equipment_item_id: uuid.UUID
    qty_unavailable: int = 1
    issue_description: str


@router.get("/catering/packages")
async def list_catering_packages(
    principal: Principal = Depends(require_permission("catering", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(CateringPackage)
    if principal.effective_branch_id:
        q = q.where(CateringPackage.branch_id == principal.effective_branch_id)
    rows = (await db.execute(q)).scalars().all()
    return {
        "items": [
            {
                "id": str(p.id),
                "code": p.code,
                "name_en": p.name_en,
                "name_kh": p.name_kh,
                "description_en": p.description_en,
                "price_per_person_usd": float(p.price_per_person_usd),
                "min_headcount": p.min_headcount,
                "lead_time_mins": p.lead_time_mins,
            }
            for p in rows
        ]
    }


@router.post("/catering/packages")
async def create_catering_package(
    body: CateringPackageCreate,
    principal: Principal = Depends(require_permission("catering", "create")),
    db: AsyncSession = Depends(get_db),
):
    bid = principal.effective_branch_id or (await db.execute(select(Branch.id).limit(1))).scalar_one()
    p = CateringPackage(
        branch_id=bid,
        code=body.code.upper().strip(),
        name_en=body.name_en,
        name_kh=body.name_kh or body.name_en,
        description_en=body.description_en,
        price_per_person_usd=body.price_per_person_usd,
        min_headcount=body.min_headcount,
        lead_time_mins=body.lead_time_mins,
    )
    db.add(p)
    await db.commit()
    return {"id": str(p.id), "code": p.code}


@router.get("/equipment/maintenance-logs")
async def list_equipment_maintenance(
    principal: Principal = Depends(require_permission("equipment", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(EquipmentMaintenanceLog).order_by(desc(EquipmentMaintenanceLog.created_at)).limit(100)
    if principal.effective_branch_id:
        q = q.where(EquipmentMaintenanceLog.branch_id == principal.effective_branch_id)
    logs = (await db.execute(q)).scalars().all()
    eqs = {e.id: e for e in (await db.execute(select(EquipmentItem))).scalars().all()}
    return {
        "items": [
            {
                "id": str(m.id),
                "equipment_item_id": str(m.equipment_item_id),
                "equipment_name": eqs[m.equipment_item_id].name_en if m.equipment_item_id in eqs else "",
                "qty_unavailable": m.qty_unavailable,
                "status": m.status,
                "issue_description": m.issue_description,
                "created_at": m.created_at.isoformat(),
            }
            for m in logs
        ]
    }


@router.post("/equipment/maintenance-logs")
async def create_equipment_maintenance(
    body: EquipmentMaintCreate,
    principal: Principal = Depends(require_permission("equipment", "update")),
    db: AsyncSession = Depends(get_db),
):
    eq = (await db.execute(select(EquipmentItem).where(EquipmentItem.id == body.equipment_item_id))).scalar_one_or_none()
    if not eq:
        raise not_found("Equipment item not found")
    log = EquipmentMaintenanceLog(
        branch_id=eq.branch_id,
        equipment_item_id=eq.id,
        qty_unavailable=body.qty_unavailable,
        status="open",
        issue_description=body.issue_description,
    )
    db.add(log)
    await db.commit()
    return {"id": str(log.id), "status": "open"}


@router.post("/equipment/maintenance-logs/{log_id}/resolve")
async def resolve_equipment_maintenance(
    log_id: uuid.UUID,
    principal: Principal = Depends(require_permission("equipment", "process")),
    db: AsyncSession = Depends(get_db),
):
    log = (await db.execute(select(EquipmentMaintenanceLog).where(EquipmentMaintenanceLog.id == log_id))).scalar_one_or_none()
    if not log:
        raise not_found("Maintenance log not found")
    log.status = "resolved"
    log.resolved_at = datetime.now(timezone.utc)
    log.resolved_by = principal.user.id
    await db.commit()
    return {"id": str(log.id), "status": "resolved"}


# ── M08 SLA POLICIES ────────────────────────────────────────────────────────────
class SlaPolicyUpdate(BaseModel):
    acknowledge_target_mins: int
    resolve_target_mins: int
    escalate_to_manager_mins: int


@router.get("/support/sla-policies")
async def list_sla_policies(
    principal: Principal = Depends(require_permission("support", "view")),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(select(SlaPolicy).order_by(SlaPolicy.issue_type))).scalars().all()
    return {
        "items": [
            {
                "id": str(p.id),
                "issue_type": p.issue_type,
                "acknowledge_target_mins": p.acknowledge_target_mins,
                "resolve_target_mins": p.resolve_target_mins,
                "escalate_to_manager_mins": p.escalate_to_manager_mins,
            }
            for p in rows
        ]
    }


@router.put("/support/sla-policies/{policy_id}")
async def update_sla_policy(
    policy_id: uuid.UUID,
    body: SlaPolicyUpdate,
    principal: Principal = Depends(require_permission("support", "update")),
    db: AsyncSession = Depends(get_db),
):
    p = (await db.execute(select(SlaPolicy).where(SlaPolicy.id == policy_id))).scalar_one_or_none()
    if not p:
        raise not_found("SLA policy not found")
    p.acknowledge_target_mins = body.acknowledge_target_mins
    p.resolve_target_mins = body.resolve_target_mins
    p.escalate_to_manager_mins = body.escalate_to_manager_mins
    await db.commit()
    return {"id": str(p.id), "updated": True}


# ── M11 TELEGRAM TEMPLATES & DELIVERIES RETRY ───────────────────────────────────
class TemplateUpsert(BaseModel):
    code: str
    channel: str = "telegram"
    subject_en: str = ""
    body_en: str
    body_kh: str = ""


@router.get("/telegram/templates")
async def list_notification_templates(
    principal: Principal = Depends(require_permission("telegram", "view")),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(select(NotificationTemplate).order_by(NotificationTemplate.code))).scalars().all()
    return {
        "items": [
            {"id": str(t.id), "code": t.code, "channel": t.channel, "subject_en": t.subject_en, "body_en": t.body_en, "body_kh": t.body_kh}
            for t in rows
        ]
    }


@router.post("/telegram/templates")
async def upsert_notification_template(
    body: TemplateUpsert,
    principal: Principal = Depends(require_permission("telegram", "update")),
    db: AsyncSession = Depends(get_db),
):
    existing = (await db.execute(select(NotificationTemplate).where(NotificationTemplate.code == body.code))).scalar_one_or_none()
    if existing:
        existing.subject_en = body.subject_en
        existing.body_en = body.body_en
        existing.body_kh = body.body_kh
        await db.commit()
        return {"id": str(existing.id), "code": existing.code}
    t = NotificationTemplate(code=body.code.upper().strip(), channel=body.channel, subject_en=body.subject_en, body_en=body.body_en, body_kh=body.body_kh)
    db.add(t)
    await db.commit()
    return {"id": str(t.id), "code": t.code}


@router.get("/telegram/deliveries")
async def list_notification_deliveries(
    principal: Principal = Depends(require_permission("telegram", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(NotificationDelivery).order_by(desc(NotificationDelivery.created_at)).limit(100)
    if principal.effective_branch_id:
        q = q.where((NotificationDelivery.branch_id == principal.effective_branch_id) | (NotificationDelivery.branch_id.is_(None)))
    rows = (await db.execute(q)).scalars().all()
    return {
        "items": [
            {
                "id": str(d.id),
                "channel": d.channel,
                "target": d.target,
                "template_code": d.template_code,
                "payload_text": d.payload_text,
                "status": d.status,
                "retry_count": d.retry_count,
                "created_at": d.created_at.isoformat(),
            }
            for d in rows
        ]
    }


@router.post("/telegram/deliveries/{delivery_id}/retry")
async def retry_notification_delivery(
    delivery_id: uuid.UUID,
    principal: Principal = Depends(require_permission("telegram", "process")),
    db: AsyncSession = Depends(get_db),
):
    d = (await db.execute(select(NotificationDelivery).where(NotificationDelivery.id == delivery_id))).scalar_one_or_none()
    if not d:
        raise not_found("Delivery log not found")
    ok, err = await send_telegram_message(d.target, d.payload_text)
    d.retry_count += 1
    d.status = "sent" if ok else "failed"
    d.error_message = err
    await db.commit()
    return {"id": str(d.id), "status": d.status, "retry_count": d.retry_count}


# ── M14 EXCHANGE RATES, TAX CODES & ARQ JOB RUNS ────────────────────────────────
class ExchangeRateCreate(BaseModel):
    rate: Decimal
    effective_date: date | None = None


class TaxCodeCreate(BaseModel):
    code: str
    name_en: str
    name_kh: str = ""
    rate_pct: Decimal
    is_default: bool = False


@router.post("/system/exchange-rates")
async def create_exchange_rate(
    body: ExchangeRateCreate,
    principal: Principal = Depends(require_permission("admin", "update")),
    db: AsyncSession = Depends(get_db),
):
    er = ExchangeRate(
        from_currency="USD",
        to_currency="KHR",
        rate=body.rate,
        effective_date=body.effective_date or datetime.now(timezone.utc).date(),
        is_active=True,
    )
    db.add(er)
    await db.commit()
    return {"id": str(er.id), "rate": float(er.rate)}


@router.post("/system/tax-codes")
async def create_tax_code(
    body: TaxCodeCreate,
    principal: Principal = Depends(require_permission("admin", "update")),
    db: AsyncSession = Depends(get_db),
):
    tc = TaxCode(
        code=body.code.upper().strip(),
        name_en=body.name_en,
        name_kh=body.name_kh or body.name_en,
        rate_pct=body.rate_pct,
        is_default=body.is_default,
    )
    db.add(tc)
    await db.commit()
    return {"id": str(tc.id), "code": tc.code}


@router.get("/system/arq-jobs")
async def list_arq_jobs(
    principal: Principal = Depends(require_permission("admin", "view")),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(select(ArqJobRun).order_by(desc(ArqJobRun.started_at)).limit(50))).scalars().all()
    return {
        "items": [
            {
                "id": str(j.id),
                "job_name": j.job_name,
                "status": j.status,
                "affected_count": j.affected_count,
                "detail": j.detail,
                "started_at": j.started_at.isoformat(),
            }
            for j in rows
        ]
    }
