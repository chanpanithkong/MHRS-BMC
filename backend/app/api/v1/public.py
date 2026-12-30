"""Public Storefront, Online/Mini-App Booking, Table QR Hub, Door Tablet & Lobby Signage Endpoints."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import uuid

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import bad_request, not_found, unprocessable
from app.core.security import generate_secure_token
from app.models.billing import KhqrTransaction
from app.models.bookings import Booking, BookingLockEvent, BookingStatusHistory
from app.models.branches import Branch
from app.models.catering import CateringItem, CateringPackage
from app.models.customers import Customer, DigitalMeetingBrief
from app.models.equipment import BookingEquipment, EquipmentItem, RoomFixedEquipment
from app.models.rooms import Room, RoomLayout, RoomStatusLog
from app.models.signage import SignageAnnouncement
from app.models.support import WifiQrScan
from app.services.billing_service import create_khqr_charge, generate_unified_invoice, settle_khqr_transaction
from app.services.booking_lock import (
    acquire_split_hall_locks,
    compute_room_fee_usd,
    resolve_split_hall_family,
    validate_and_compute_booking_window,
)
from app.services.catering_service import create_catering_order
from app.services.it_support_service import create_support_ticket
from app.services.numbering_service import get_default_tax_code, get_effective_exchange_rate, next_document_number
from app.services.wifi_qr import build_wifi_qr_payload

router = APIRouter(prefix="/public", tags=["Public Portal, Table QR & Digital Signage"])


class PublicBookingRequest(BaseModel):
    branch_id: uuid.UUID
    room_id: uuid.UUID
    event_title: str
    slot_type: str = "morning"
    start_time: datetime
    end_time: datetime
    headcount: int = 10
    layout_type: str = "boardroom"
    host_name: str
    company_name: str = ""
    phone: str
    email: str = ""
    source_channel: str = "public_web"
    special_notes: str = ""
    catering_items: list[dict] = []
    equipment_items: list[dict] = []
    khqr_currency: str = "USD"


class TableQrSnackRequest(BaseModel):
    items: list[dict]
    dietary_notes: str = ""


class TableQrTechHelpRequest(BaseModel):
    issue_type: str  # av_issue|wifi|adapter|ac_light|catering_issue
    description: str = ""


class DoorCheckinRequest(BaseModel):
    checkin_token: str


@router.get("/storefront")
async def get_public_storefront(db: AsyncSession = Depends(get_db)):
    """Zero-PII database-driven public storefront synced live from Admin Console master tables."""
    branches = (await db.execute(select(Branch).where(Branch.is_active.is_(True)).order_by(Branch.code))).scalars().all()
    rooms = (await db.execute(select(Room).where(Room.is_active.is_(True)).order_by(Room.code))).scalars().all()
    packages = (await db.execute(select(CateringPackage).where(CateringPackage.is_active.is_(True)))).scalars().all()
    catering = (await db.execute(select(CateringItem).where(CateringItem.is_available.is_(True)))).scalars().all()
    equipment = (await db.execute(select(EquipmentItem).where(EquipmentItem.is_active.is_(True), EquipmentItem.is_fixed.is_(False)))).scalars().all()
    bookings = (await db.execute(select(Booking).where(Booking.status != "cancelled"))).scalars().all()

    booking_counts: dict[uuid.UUID, int] = {}
    for b in bookings:
        booking_counts[b.room_id] = booking_counts.get(b.room_id, 0) + 1

    global_rate = await get_effective_exchange_rate(db, None)
    branch_map = {b.id: b for b in branches}

    # Note: wifi_password is strictly excluded from public storefront (NFR-30, BR-SUP-01)
    return {
        "brand_name": "Mekong Pavilion Venues",
        "global_exchange_rate_khr": float(global_rate),
        "default_deposit_pct": settings.DEFAULT_DEPOSIT_PCT,
        "contact": {
            "phone": branches[0].phone if branches else "+855 23 998 410",
            "email": branches[0].email if branches else "events@mekongpavilion.com.kh",
            "address_en": branches[0].address_en if branches else "Phnom Penh, Cambodia",
            "address_kh": branches[0].address_kh if branches else "ភ្នំពេញ កម្ពុជា",
        },
        "branches": [
            {
                "id": str(b.id),
                "code": b.code,
                "name_en": b.name_en,
                "name_kh": b.name_kh,
                "address_en": b.address_en,
                "address_kh": b.address_kh,
                "phone": b.phone,
                "email": b.email,
                "map_url": b.map_url,
                "parking_info_en": b.parking_info_en,
                "parking_info_kh": b.parking_info_kh,
                "exchange_rate_khr": float(b.exchange_rate_override or global_rate),
                "open_time": b.open_time.strftime("%H:%M"),
                "close_time": b.close_time.strftime("%H:%M"),
            }
            for b in branches
        ],
        "rooms": [
            {
                "id": str(r.id),
                "branch_id": str(r.branch_id),
                "branch_code": branch_map[r.branch_id].code if r.branch_id in branch_map else "",
                "branch_name_en": branch_map[r.branch_id].name_en if r.branch_id in branch_map else "",
                "parent_room_id": str(r.parent_room_id) if r.parent_room_id else None,
                "code": r.code,
                "name_en": r.name_en,
                "name_kh": r.name_kh,
                "floor": r.floor,
                "room_type": r.room_type,
                "capacity": r.capacity,
                "hourly_rate_usd": float(r.hourly_rate_usd),
                "half_day_rate_usd": float(r.half_day_rate_usd),
                "full_day_rate_usd": float(r.full_day_rate_usd),
                "setup_buffer_mins": r.setup_buffer_mins,
                "teardown_buffer_mins": r.teardown_buffer_mins,
                "ghost_release_eligible": r.ghost_release_eligible,
                "status": r.status,
                "qr_token": r.qr_token,
                "amenities": r.amenities_json,
                "description_en": r.description_en,
                "description_kh": r.description_kh,
                "booking_count": booking_counts.get(r.id, 0),
            }
            for r in sorted(rooms, key=lambda x: booking_counts.get(x.id, 0), reverse=True)
        ],
        "catering_packages": [
            {
                "id": str(p.id),
                "branch_id": str(p.branch_id),
                "code": p.code,
                "name_en": p.name_en,
                "name_kh": p.name_kh,
                "description_en": p.description_en,
                "price_per_person_usd": float(p.price_per_person_usd),
                "min_headcount": p.min_headcount,
                "lead_time_mins": p.lead_time_mins,
            }
            for p in packages
        ],
        "catering_items": [
            {
                "id": str(c.id),
                "branch_id": str(c.branch_id),
                "code": c.code,
                "category": c.category,
                "name_en": c.name_en,
                "name_kh": c.name_kh,
                "unit": c.unit,
                "unit_price_usd": float(c.unit_price_usd),
                "min_qty": c.min_qty,
                "lead_time_mins": c.lead_time_mins,
                "table_qr_enabled": c.table_qr_enabled,
            }
            for c in catering
        ],
        "equipment_items": [
            {
                "id": str(e.id),
                "branch_id": str(e.branch_id),
                "code": e.code,
                "category": e.category,
                "name_en": e.name_en,
                "name_kh": e.name_kh,
                "total_qty": e.total_qty,
                "hourly_fee_usd": float(e.hourly_fee_usd),
            }
            for e in equipment
        ],
    }


@router.get("/availability")
async def search_availability(
    branch_id: uuid.UUID | None = None,
    start_time: datetime = Query(...),
    end_time: datetime = Query(...),
    headcount: int = Query(default=1, ge=1),
    db: AsyncSession = Depends(get_db),
):
    q = select(Room).where(Room.is_active.is_(True), Room.capacity >= headcount)
    if branch_id:
        q = q.where(Room.branch_id == branch_id)
    rooms = (await db.execute(q.order_by(Room.capacity))).scalars().all()

    results = []
    for r in rooms:
        family_ids = await resolve_split_hall_family(db, r)
        eff_start = start_time - timedelta(minutes=r.setup_buffer_mins)
        eff_end = end_time + timedelta(minutes=r.teardown_buffer_mins)
        conflict_b = (
            await db.execute(
                select(Booking).where(
                    Booking.room_id.in_(family_ids),
                    Booking.status.in_(["pending", "confirmed", "checked_in"]),
                    Booking.effective_block_start < eff_end,
                    Booking.effective_block_end > eff_start,
                ).limit(1)
            )
        ).scalar_one_or_none()
        ex_rate = await get_effective_exchange_rate(db, r.branch_id)
        results.append(
            {
                "id": str(r.id),
                "branch_id": str(r.branch_id),
                "code": r.code,
                "name_en": r.name_en,
                "name_kh": r.name_kh,
                "floor": r.floor,
                "capacity": r.capacity,
                "available": conflict_b is None,
                "conflict_reason": f"Locked by {conflict_b.booking_no}" if conflict_b else None,
                "half_day_rate_usd": float(r.half_day_rate_usd),
                "full_day_rate_usd": float(r.full_day_rate_usd),
                "hourly_rate_usd": float(r.hourly_rate_usd),
                "exchange_rate_khr": float(ex_rate),
                "amenities": r.amenities_json,
            }
        )
    return {"items": results}


@router.post("/bookings")
async def create_public_booking(body: PublicBookingRequest, db: AsyncSession = Depends(get_db)):
    room = (await db.execute(select(Room).where(Room.id == body.room_id, Room.is_active.is_(True)))).scalar_one_or_none()
    if not room:
        raise not_found("Room not found")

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

        # Find or create customer
        cust = (
            await db.execute(select(Customer).where(Customer.phone == body.phone.strip()).limit(1))
        ).scalar_one_or_none()
        if not cust:
            cust = Customer(
                branch_id=room.branch_id,
                full_name=body.host_name.strip(),
                company_name=body.company_name.strip(),
                phone=body.phone.strip(),
                email=body.email.strip(),
            )
            db.add(cust)
            await db.flush()

        room_fee = await compute_room_fee_usd(
            db, room=room, slot_type=body.slot_type, start_time=body.start_time, end_time=body.end_time
        )
        ex_rate = await get_effective_exchange_rate(db, room.branch_id)
        _, tax_rate = await get_default_tax_code(db)
        discount_usd = (room_fee * Decimal(cust.discount_pct) / Decimal("100")).quantize(Decimal("0.01"))

        equip_fee = Decimal("0.00")
        duration_hrs = Decimal(max(1, int((body.end_time - body.start_time).total_seconds() // 3600)))

        bkg_no = await next_document_number(db, "BKG")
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
            status="pending",
            payment_status="unpaid",
            source_channel=body.source_channel,
            checkin_token=generate_secure_token(24),
            exchange_rate=ex_rate,
            room_fee_usd=room_fee,
            discount_usd=discount_usd,
            special_notes=body.special_notes,
        )
        db.add(booking)
        await db.flush()

        # Equipment add-ons
        for eq_req in body.equipment_items:
            eq_id = uuid.UUID(str(eq_req["equipment_item_id"]))
            qty = int(eq_req.get("qty", 1))
            eq = (await db.execute(select(EquipmentItem).where(EquipmentItem.id == eq_id))).scalar_one_or_none()
            if eq:
                fee = (Decimal(qty) * duration_hrs * Decimal(eq.hourly_fee_usd)).quantize(Decimal("0.01"))
                equip_fee += fee
                db.add(
                    BookingEquipment(
                        booking_id=booking.id,
                        equipment_item_id=eq.id,
                        qty=qty,
                        billable_hours=duration_hrs,
                        hourly_fee_usd=Decimal(eq.hourly_fee_usd),
                        fee_usd=fee,
                    )
                )

        booking.equipment_fee_usd = equip_fee
        # Pre-order catering if provided
        if body.catering_items:
            await create_catering_order(
                db,
                branch_id=room.branch_id,
                room_id=room.id,
                booking_id=booking.id,
                order_source="pre_order",
                serve_time=body.start_time,
                headcount=body.headcount,
                dietary_notes=body.special_notes,
                items=body.catering_items,
            )

        subtotal = (Decimal(booking.room_fee_usd) + Decimal(booking.catering_fee_usd) + Decimal(booking.equipment_fee_usd) - Decimal(booking.discount_usd)).quantize(Decimal("0.01"))
        booking.tax_usd = (subtotal * tax_rate / Decimal("100")).quantize(Decimal("0.01"))
        booking.total_usd = (subtotal + booking.tax_usd).quantize(Decimal("0.01"))
        booking.deposit_usd = (booking.total_usd * Decimal(settings.DEFAULT_DEPOSIT_PCT) / Decimal("100")).quantize(Decimal("0.01"))
        booking.total_khr = (booking.total_usd * ex_rate).quantize(Decimal("1"))

        db.add(
            BookingLockEvent(
                branch_id=room.branch_id,
                room_id=room.id,
                locked_room_ids=[str(x) for x in locked_ids],
                outcome="acquired",
                detail=f"Public booking {bkg_no} locked and committed",
            )
        )
        db.add(
            BookingStatusHistory(
                booking_id=booking.id,
                from_status="none",
                to_status="pending",
                reason="Created via public booking portal",
            )
        )

        # Create shareable Digital Meeting Brief
        brief = DigitalMeetingBrief(
            booking_id=booking.id,
            share_token=generate_secure_token(24),
            title_en=booking.event_title,
            title_kh=booking.event_title,
            agenda_en=body.special_notes or "Welcome & Registration",
        )
        db.add(brief)

        inv = await generate_unified_invoice(db, booking)
        khqr = await create_khqr_charge(db, invoice=inv, currency_code=body.khqr_currency, amount_usd=booking.deposit_usd)
        await db.commit()

        return {
            "booking": {
                "id": str(booking.id),
                "booking_no": booking.booking_no,
                "status": booking.status,
                "checkin_token": booking.checkin_token,
                "brief_share_token": brief.share_token,
                "total_usd": float(booking.total_usd),
                "total_khr": float(booking.total_khr),
                "deposit_usd": float(booking.deposit_usd),
            },
            "invoice_no": inv.invoice_no,
            "khqr": {
                "id": str(khqr.id),
                "mode": khqr.mode,
                "currency_code": khqr.currency_code,
                "amount": float(khqr.amount),
                "amount_usd": float(khqr.amount_usd),
                "qr_payload": khqr.qr_payload,
                "md5_hash": khqr.md5_hash,
                "status": khqr.status,
                "expires_at": khqr.expires_at.isoformat(),
            },
        }


@router.post("/khqr/{khqr_id}/simulate")
async def public_simulate_khqr(khqr_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Sandbox settlement trigger for public checkout demo & acceptance tests (BR-BIL-03)."""
    tx = (await db.execute(select(KhqrTransaction).where(KhqrTransaction.id == khqr_id))).scalar_one_or_none()
    if not tx:
        raise not_found("KHQR transaction not found")
    if tx.mode != "sandbox":
        raise bad_request("SANDBOX_ONLY", "Simulation is only allowed in sandbox mode")
    pay = await settle_khqr_transaction(db, tx)
    await db.commit()
    return {
        "status": "paid",
        "payment_no": pay.payment_no,
        "amount_usd": float(pay.amount_usd),
    }


@router.get("/table-hub/{qr_token}")
async def get_table_qr_hub(qr_token: str, request: Request, db: AsyncSession = Depends(get_db)):
    """In-Room Table QR Hub: room info, active meeting, Wi-Fi QR payload, instant snack menu (FR-051..054)."""
    room = (await db.execute(select(Room).where(Room.qr_token == qr_token, Room.is_active.is_(True)))).scalar_one_or_none()
    if not room:
        raise not_found("Invalid or rotated Table QR token")

    branch = (await db.execute(select(Branch).where(Branch.id == room.branch_id))).scalar_one()
    now = datetime.now(timezone.utc)

    db.add(
        WifiQrScan(
            branch_id=room.branch_id,
            room_id=room.id,
            user_agent=request.headers.get("user-agent", "")[:240],
        )
    )
    await db.commit()

    bookings = (
        await db.execute(
            select(Booking)
            .where(Booking.room_id == room.id, Booking.status.in_(["confirmed", "checked_in"]))
            .order_by(Booking.start_time)
        )
    ).scalars().all()

    def _aw(dt: datetime) -> datetime:
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)

    current_booking = next((b for b in bookings if _aw(b.start_time) <= now <= _aw(b.end_time)), None)
    next_booking = next((b for b in bookings if _aw(b.start_time) > now), None)

    instant_snacks = (
        await db.execute(
            select(CateringItem).where(
                CateringItem.branch_id == room.branch_id,
                CateringItem.is_available.is_(True),
                CateringItem.table_qr_enabled.is_(True),
            )
        )
    ).scalars().all()

    fixed_eq = (
        await db.execute(
            select(EquipmentItem)
            .join(RoomFixedEquipment, RoomFixedEquipment.equipment_item_id == EquipmentItem.id)
            .where(RoomFixedEquipment.room_id == room.id)
        )
    ).scalars().all()

    ex_rate = await get_effective_exchange_rate(db, branch.id)

    return {
        "room": {
            "id": str(room.id),
            "code": room.code,
            "name_en": room.name_en,
            "name_kh": room.name_kh,
            "floor": room.floor,
            "capacity": room.capacity,
            "status": room.status,
            "amenities": room.amenities_json,
            "fixed_equipment": [{"name_en": e.name_en, "name_kh": e.name_kh} for e in fixed_eq],
        },
        "branch": {
            "id": str(branch.id),
            "name_en": branch.name_en,
            "name_kh": branch.name_kh,
            "exchange_rate_khr": float(ex_rate),
        },
        "wifi": {
            "ssid": branch.wifi_ssid,
            "password": branch.wifi_password,
            "qr_payload": build_wifi_qr_payload(branch.wifi_ssid, branch.wifi_password),
        },
        "current_booking": (
            {
                "id": str(current_booking.id),
                "booking_no": current_booking.booking_no,
                "event_title": current_booking.event_title,
                "end_time": current_booking.end_time.isoformat(),
            }
            if current_booking
            else None
        ),
        "next_booking": (
            {
                "booking_no": next_booking.booking_no,
                "event_title": next_booking.event_title,
                "start_time": next_booking.start_time.isoformat(),
            }
            if next_booking
            else None
        ),
        "instant_snacks": [
            {
                "id": str(c.id),
                "code": c.code,
                "category": c.category,
                "name_en": c.name_en,
                "name_kh": c.name_kh,
                "unit": c.unit,
                "unit_price_usd": float(c.unit_price_usd),
                "unit_price_khr": int(round(float(c.unit_price_usd) * float(ex_rate))),
                "min_qty": c.min_qty,
                "lead_time_mins": c.lead_time_mins,
            }
            for c in instant_snacks
        ],
    }


@router.post("/table-hub/{qr_token}/snacks")
async def table_hub_order_snacks(qr_token: str, body: TableQrSnackRequest, db: AsyncSession = Depends(get_db)):
    room = (await db.execute(select(Room).where(Room.qr_token == qr_token, Room.is_active.is_(True)))).scalar_one_or_none()
    if not room:
        raise not_found("Invalid Table QR token")

    now = datetime.now(timezone.utc)
    active_b = (
        await db.execute(
            select(Booking).where(
                Booking.room_id == room.id,
                Booking.status.in_(["checked_in", "confirmed"]),
                Booking.start_time <= now + timedelta(minutes=30),
                Booking.end_time >= now,
            ).limit(1)
        )
    ).scalar_one_or_none()

    order = await create_catering_order(
        db,
        branch_id=room.branch_id,
        room_id=room.id,
        booking_id=active_b.id if active_b else None,
        order_source="table_qr",
        serve_time=now + timedelta(minutes=10),
        headcount=active_b.headcount if active_b else 1,
        dietary_notes=body.dietary_notes,
        items=body.items,
    )
    await db.commit()
    return {
        "order_no": order.order_no,
        "status": order.status,
        "payment_status": order.payment_status,
        "total_usd": float(order.total_usd),
        "pantry_alert_dispatched": order.pantry_alert_sent_at is not None,
    }


@router.post("/table-hub/{qr_token}/tech-help")
async def table_hub_tech_help(qr_token: str, body: TableQrTechHelpRequest, db: AsyncSession = Depends(get_db)):
    room = (await db.execute(select(Room).where(Room.qr_token == qr_token, Room.is_active.is_(True)))).scalar_one_or_none()
    if not room:
        raise not_found("Invalid Table QR token")

    now = datetime.now(timezone.utc)
    active_b = (
        await db.execute(
            select(Booking).where(
                Booking.room_id == room.id,
                Booking.status.in_(["checked_in", "confirmed"]),
                Booking.start_time <= now + timedelta(minutes=30),
                Booking.end_time >= now,
            ).limit(1)
        )
    ).scalar_one_or_none()

    ticket = await create_support_ticket(
        db,
        branch_id=room.branch_id,
        room_id=room.id,
        booking_id=active_b.id if active_b else None,
        issue_type=body.issue_type,
        description=body.description,
        source="table_qr",
    )
    await db.commit()
    return {
        "ticket_no": ticket.ticket_no,
        "status": ticket.status,
        "priority": ticket.priority,
        "telegram_message_id": ticket.telegram_message_id,
    }


@router.get("/display/room/{room_id}")
async def door_tablet_display(room_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Door Display Tablet live Green/Red/Amber feed + Wi-Fi QR (FR-057, BR-SIG-01)."""
    room = (await db.execute(select(Room).where(Room.id == room_id))).scalar_one_or_none()
    if not room:
        raise not_found("Room not found")
    branch = (await db.execute(select(Branch).where(Branch.id == room.branch_id))).scalar_one()

    now = datetime.now(timezone.utc)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    day_end = day_start + timedelta(days=1)

    bookings = (
        await db.execute(
            select(Booking)
            .where(
                Booking.room_id == room.id,
                Booking.status.in_(["confirmed", "checked_in"]),
                Booking.start_time >= day_start - timedelta(hours=4),
                Booking.start_time <= day_end,
            )
            .order_by(Booking.start_time)
        )
    ).scalars().all()

    def _aw(dt: datetime) -> datetime:
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)

    current_b = next((b for b in bookings if _aw(b.start_time) <= now <= _aw(b.end_time)), None)
    next_b = next((b for b in bookings if _aw(b.start_time) > now), None)

    if room.status in ("cleaning", "maintenance"):
        display_state = "amber"
        state_label = "Cleaning / Maintenance"
    elif current_b or room.status == "occupied":
        display_state = "red"
        state_label = "In Meeting"
    else:
        display_state = "green"
        state_label = "Available"

    return {
        "room": {
            "id": str(room.id),
            "code": room.code,
            "name_en": room.name_en,
            "name_kh": room.name_kh,
            "floor": room.floor,
            "capacity": room.capacity,
            "status": room.status,
            "qr_token": room.qr_token,
        },
        "branch_name_en": branch.name_en,
        "branch_name_kh": branch.name_kh,
        "display_state": display_state,
        "state_label": state_label,
        "wifi_qr_payload": build_wifi_qr_payload(branch.wifi_ssid, branch.wifi_password),
        "wifi_ssid": branch.wifi_ssid,
        "current_booking": (
            {
                "id": str(current_b.id),
                "booking_no": current_b.booking_no,
                "event_title": current_b.event_title,
                "start_time": current_b.start_time.isoformat(),
                "end_time": current_b.end_time.isoformat(),
                "status": current_b.status,
                "can_checkin": current_b.status == "confirmed" and current_b.checked_in_at is None,
            }
            if current_b
            else None
        ),
        "next_booking": (
            {
                "booking_no": next_b.booking_no,
                "event_title": next_b.event_title,
                "start_time": next_b.start_time.isoformat(),
                "end_time": next_b.end_time.isoformat(),
            }
            if next_b
            else None
        ),
        "today_schedule": [
            {
                "booking_no": b.booking_no,
                "event_title": b.event_title,
                "start_time": b.start_time.isoformat(),
                "end_time": b.end_time.isoformat(),
                "status": b.status,
            }
            for b in bookings
        ],
    }


@router.post("/display/room/{room_id}/checkin")
async def door_tablet_checkin(room_id: uuid.UUID, body: DoorCheckinRequest, db: AsyncSession = Depends(get_db)):
    """On-tablet Host Check-In preventing 15-minute ghost release (FR-058)."""
    booking = (
        await db.execute(
            select(Booking).where(Booking.room_id == room_id, Booking.checkin_token == body.checkin_token)
        )
    ).scalar_one_or_none()
    if not booking:
        raise not_found("Invalid check-in token for this room")
    if booking.status not in ("confirmed", "pending"):
        raise unprocessable("INVALID_STATE", f"Cannot check in booking in state {booking.status}")

    now = datetime.now(timezone.utc)
    prev = booking.status
    booking.status = "checked_in"
    booking.checked_in_at = now
    room = (await db.execute(select(Room).where(Room.id == room_id))).scalar_one()
    prev_room = room.status
    room.status = "occupied"
    db.add(RoomStatusLog(room_id=room.id, previous_status=prev_room, new_status="occupied", reason=f"Door tablet check-in {booking.booking_no}"))
    db.add(BookingStatusHistory(booking_id=booking.id, from_status=prev, to_status="checked_in", reason="On-tablet check-in"))
    await db.commit()
    return {"status": "checked_in", "booking_no": booking.booking_no, "checked_in_at": now.isoformat()}


@router.get("/display/lobby/{branch_id}")
async def lobby_signage_board(branch_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """16:9 TV-ready Lobby Digital Signage Board (FR-059)."""
    branch = (await db.execute(select(Branch).where(Branch.id == branch_id))).scalar_one_or_none()
    if not branch:
        raise not_found("Branch not found")

    rooms = (await db.execute(select(Room).where(Room.branch_id == branch_id, Room.is_active.is_(True)).order_by(Room.floor, Room.code))).scalars().all()
    room_map = {r.id: r for r in rooms}

    now = datetime.now(timezone.utc)
    bookings = (
        await db.execute(
            select(Booking)
            .where(Booking.branch_id == branch_id, Booking.status.in_(["confirmed", "checked_in"]))
            .order_by(Booking.start_time)
            .limit(30)
        )
    ).scalars().all()

    announcements = (
        await db.execute(
            select(SignageAnnouncement).where(SignageAnnouncement.branch_id == branch_id, SignageAnnouncement.is_active.is_(True))
        )
    ).scalars().all()

    return {
        "branch": {
            "id": str(branch.id),
            "code": branch.code,
            "name_en": branch.name_en,
            "name_kh": branch.name_kh,
        },
        "server_time": now.isoformat(),
        "events": [
            {
                "booking_no": b.booking_no,
                "event_title": b.event_title,
                "room_name_en": room_map[b.room_id].name_en if b.room_id in room_map else "Hall",
                "room_name_kh": room_map[b.room_id].name_kh if b.room_id in room_map else "",
                "floor": room_map[b.room_id].floor if b.room_id in room_map else "1F",
                "room_status": room_map[b.room_id].status if b.room_id in room_map else "available",
                "start_time": b.start_time.isoformat(),
                "end_time": b.end_time.isoformat(),
                "status": b.status,
            }
            for b in bookings
        ],
        "announcements": [
            {
                "id": str(a.id),
                "title_en": a.title_en,
                "title_kh": a.title_kh,
                "body_en": a.body_en,
                "body_kh": a.body_kh,
            }
            for a in announcements
        ],
    }


@router.get("/brief/{share_token}")
async def get_digital_meeting_brief(share_token: str, db: AsyncSession = Depends(get_db)):
    """Shareable Digital Meeting Brief (FR-027)."""
    brief = (
        await db.execute(select(DigitalMeetingBrief).where(DigitalMeetingBrief.share_token == share_token))
    ).scalar_one_or_none()
    if not brief:
        raise not_found("Meeting brief not found")
    booking = (await db.execute(select(Booking).where(Booking.id == brief.booking_id))).scalar_one()
    room = (await db.execute(select(Room).where(Room.id == booking.room_id))).scalar_one()
    branch = (await db.execute(select(Branch).where(Branch.id == booking.branch_id))).scalar_one()

    return {
        "title_en": brief.title_en,
        "title_kh": brief.title_kh,
        "agenda_en": brief.agenda_en,
        "agenda_kh": brief.agenda_kh,
        "booking_no": booking.booking_no,
        "start_time": booking.start_time.isoformat(),
        "end_time": booking.end_time.isoformat(),
        "headcount": booking.headcount,
        "checkin_token": booking.checkin_token,
        "room": {"name_en": room.name_en, "name_kh": room.name_kh, "floor": room.floor},
        "branch": {
            "name_en": branch.name_en,
            "name_kh": branch.name_kh,
            "address_en": branch.address_en,
            "address_kh": branch.address_kh,
            "map_url": branch.map_url,
            "parking_info_en": branch.parking_info_en,
            "parking_info_kh": branch.parking_info_kh,
        },
    }
