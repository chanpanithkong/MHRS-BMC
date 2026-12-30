"""Catering/Pantry, AV Equipment, IT Support Tickets & Digital Signage Endpoints (M06-M09)."""

from datetime import datetime, timezone
from decimal import Decimal
import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import Principal, require_permission
from app.core.exceptions import not_found, unprocessable
from app.core.security import generate_secure_token
from app.models.bookings import Booking
from app.models.branches import Branch
from app.models.catering import BookingCateringItem, BookingCateringOrder, CateringItem, CateringPackage
from app.models.equipment import BookingEquipment, EquipmentChecklist, EquipmentItem, EquipmentMaintenanceLog
from app.models.rooms import Room
from app.models.signage import SignageAnnouncement, SignageDevice, SignageHeartbeat
from app.models.support import SlaPolicy, SupportTicket, SupportTicketEvent
from app.services.catering_service import create_catering_order, run_pantry_alert_sweep, transition_catering_status
from app.services.it_support_service import create_support_ticket, run_it_tech_check_and_sla_sweep, update_ticket_status

router = APIRouter(tags=["Operations: Catering, Equipment, Support & Signage"])


# ── M06 CATERING & PANTRY ───────────────────────────────────────────────────────
class CateringItemCreate(BaseModel):
    branch_id: uuid.UUID | None = None
    code: str
    category: str = "coffee_break"
    name_en: str
    name_kh: str
    unit: str = "per_person"
    unit_price_usd: Decimal
    min_qty: int = 1
    lead_time_mins: int = 15
    table_qr_enabled: bool = True


class CateringOrderCreate(BaseModel):
    branch_id: uuid.UUID | None = None
    room_id: uuid.UUID
    booking_id: uuid.UUID | None = None
    order_source: str = "pre_order"
    serve_time: datetime
    headcount: int = 10
    dietary_notes: str = ""
    items: list[dict]


class PantryTransitionRequest(BaseModel):
    status: str  # preparing|delivered|cancelled
    notes: str = ""


@router.get("/catering/items")
async def list_catering_items(
    principal: Principal = Depends(require_permission("catering", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(CateringItem).order_by(CateringItem.code)
    if principal.effective_branch_id:
        q = q.where(CateringItem.branch_id == principal.effective_branch_id)
    items = (await db.execute(q)).scalars().all()
    return {
        "items": [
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
                "is_available": c.is_available,
            }
            for c in items
        ]
    }


@router.post("/catering/items")
async def create_catering_item(
    body: CateringItemCreate,
    principal: Principal = Depends(require_permission("catering", "create")),
    db: AsyncSession = Depends(get_db),
):
    bid = principal.effective_branch_id or body.branch_id
    if not bid:
        bid = (await db.execute(select(Branch.id).limit(1))).scalar_one()
    item = CateringItem(
        branch_id=bid,
        code=body.code.upper().strip(),
        category=body.category,
        name_en=body.name_en,
        name_kh=body.name_kh,
        unit=body.unit,
        unit_price_usd=body.unit_price_usd,
        min_qty=body.min_qty,
        lead_time_mins=body.lead_time_mins,
        table_qr_enabled=body.table_qr_enabled,
    )
    db.add(item)
    await db.commit()
    return {"id": str(item.id), "code": item.code}


@router.get("/catering/pantry-queue")
async def get_pantry_queue(
    principal: Principal = Depends(require_permission("catering", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(BookingCateringOrder).order_by(BookingCateringOrder.serve_time.asc()).limit(100)
    if principal.effective_branch_id:
        q = q.where(BookingCateringOrder.branch_id == principal.effective_branch_id)
    orders = (await db.execute(q)).scalars().all()
    rooms = {r.id: r for r in (await db.execute(select(Room))).scalars().all()}
    order_ids = [o.id for o in orders]
    lines = (
        await db.execute(select(BookingCateringItem).where(BookingCateringItem.catering_order_id.in_(order_ids)))
    ).scalars().all() if order_ids else []
    line_map: dict[uuid.UUID, list] = {}
    for ln in lines:
        line_map.setdefault(ln.catering_order_id, []).append(
            {"name": ln.item_name_en, "qty": ln.qty, "line_total_usd": float(ln.line_total_usd)}
        )

    return {
        "items": [
            {
                "id": str(o.id),
                "order_no": o.order_no,
                "room_id": str(o.room_id),
                "room_name_en": rooms[o.room_id].name_en if o.room_id in rooms else "Room",
                "order_source": o.order_source,
                "serve_time": o.serve_time.isoformat(),
                "headcount": o.headcount,
                "dietary_notes": o.dietary_notes,
                "status": o.status,
                "payment_status": o.payment_status,
                "total_usd": float(o.total_usd),
                "pantry_alert_sent_at": o.pantry_alert_sent_at.isoformat() if o.pantry_alert_sent_at else None,
                "lines": line_map.get(o.id, []),
            }
            for o in orders
        ]
    }


@router.post("/catering/orders")
async def create_staff_catering_order(
    body: CateringOrderCreate,
    principal: Principal = Depends(require_permission("catering", "create")),
    db: AsyncSession = Depends(get_db),
):
    room = (await db.execute(select(Room).where(Room.id == body.room_id))).scalar_one_or_none()
    if not room:
        raise not_found("Room not found")
    order = await create_catering_order(
        db,
        branch_id=room.branch_id,
        room_id=room.id,
        booking_id=body.booking_id,
        order_source=body.order_source,
        serve_time=body.serve_time,
        headcount=body.headcount,
        dietary_notes=body.dietary_notes,
        items=body.items,
    )
    await db.commit()
    return {"id": str(order.id), "order_no": order.order_no, "total_usd": float(order.total_usd)}


@router.post("/catering/orders/{order_id}/transition")
async def transition_pantry_order(
    order_id: uuid.UUID,
    body: PantryTransitionRequest,
    principal: Principal = Depends(require_permission("catering", "process")),
    db: AsyncSession = Depends(get_db),
):
    order = (await db.execute(select(BookingCateringOrder).where(BookingCateringOrder.id == order_id))).scalar_one_or_none()
    if not order:
        raise not_found("Catering order not found")
    await transition_catering_status(db, order=order, new_status=body.status, actor_id=principal.user.id, notes=body.notes)
    await db.commit()
    return {"id": str(order.id), "status": order.status}


@router.post("/catering/alerts/run")
async def trigger_pantry_alerts(
    principal: Principal = Depends(require_permission("catering", "process")),
    db: AsyncSession = Depends(get_db),
):
    count = await run_pantry_alert_sweep(db)
    await db.commit()
    return {"alerts_dispatched": count}


# ── M07 EQUIPMENT & IT CHECKLISTS ───────────────────────────────────────────────
class EquipmentCreate(BaseModel):
    branch_id: uuid.UUID | None = None
    code: str
    category: str = "av"
    name_en: str
    name_kh: str
    is_fixed: bool = False
    total_qty: int = 2
    hourly_fee_usd: Decimal = Decimal("10.00")
    requires_it_check: bool = True


@router.get("/equipment/items")
async def list_equipment_items(
    principal: Principal = Depends(require_permission("equipment", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(EquipmentItem).order_by(EquipmentItem.code)
    if principal.effective_branch_id:
        q = q.where(EquipmentItem.branch_id == principal.effective_branch_id)
    items = (await db.execute(q)).scalars().all()
    return {
        "items": [
            {
                "id": str(e.id),
                "branch_id": str(e.branch_id),
                "code": e.code,
                "category": e.category,
                "name_en": e.name_en,
                "name_kh": e.name_kh,
                "is_fixed": e.is_fixed,
                "total_qty": e.total_qty,
                "hourly_fee_usd": float(e.hourly_fee_usd),
                "requires_it_check": e.requires_it_check,
                "is_active": e.is_active,
            }
            for e in items
        ]
    }


@router.post("/equipment/items")
async def create_equipment_item(
    body: EquipmentCreate,
    principal: Principal = Depends(require_permission("equipment", "create")),
    db: AsyncSession = Depends(get_db),
):
    bid = principal.effective_branch_id or body.branch_id or (await db.execute(select(Branch.id).limit(1))).scalar_one()
    eq = EquipmentItem(
        branch_id=bid,
        code=body.code.upper().strip(),
        category=body.category,
        name_en=body.name_en,
        name_kh=body.name_kh,
        is_fixed=body.is_fixed,
        total_qty=body.total_qty,
        hourly_fee_usd=body.hourly_fee_usd,
        requires_it_check=body.requires_it_check,
    )
    db.add(eq)
    await db.commit()
    return {"id": str(eq.id), "code": eq.code}


@router.get("/equipment/checklists")
async def list_equipment_checklists(
    principal: Principal = Depends(require_permission("equipment", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(EquipmentChecklist).order_by(desc(EquipmentChecklist.scheduled_check_at)).limit(50)
    if principal.effective_branch_id:
        q = q.where(EquipmentChecklist.branch_id == principal.effective_branch_id)
    chks = (await db.execute(q)).scalars().all()
    rooms = {r.id: r for r in (await db.execute(select(Room))).scalars().all()}
    bookings = {b.id: b for b in (await db.execute(select(Booking))).scalars().all()}
    return {
        "items": [
            {
                "id": str(c.id),
                "booking_no": bookings[c.booking_id].booking_no if c.booking_id in bookings else "",
                "room_name_en": rooms[c.room_id].name_en if c.room_id in rooms else "",
                "scheduled_check_at": c.scheduled_check_at.isoformat(),
                "status": c.status,
                "notes": c.notes,
                "verified_at": c.verified_at.isoformat() if c.verified_at else None,
            }
            for c in chks
        ]
    }


@router.post("/equipment/checklists/{checklist_id}/verify")
async def verify_equipment_checklist(
    checklist_id: uuid.UUID,
    status: str = "verified",
    notes: str = "",
    principal: Principal = Depends(require_permission("equipment", "process")),
    db: AsyncSession = Depends(get_db),
):
    chk = (await db.execute(select(EquipmentChecklist).where(EquipmentChecklist.id == checklist_id))).scalar_one_or_none()
    if not chk:
        raise not_found("Checklist not found")
    chk.status = status if status in ("verified", "issue_flagged") else "verified"
    chk.verified_by = principal.user.id
    chk.verified_at = datetime.now(timezone.utc)
    if notes:
        chk.notes = notes
    await db.commit()
    return {"id": str(chk.id), "status": chk.status}


# ── M08 SUPPORT TICKETS & SLA ───────────────────────────────────────────────────
class StaffTicketCreate(BaseModel):
    room_id: uuid.UUID
    booking_id: uuid.UUID | None = None
    issue_type: str = "av_issue"
    description: str = ""


class TicketActionRequest(BaseModel):
    action: str  # acknowledge | resolve
    notes: str = ""


@router.get("/support/tickets")
async def list_support_tickets(
    status: str | None = None,
    principal: Principal = Depends(require_permission("support", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(SupportTicket).order_by(desc(SupportTicket.created_at)).limit(100)
    if principal.effective_branch_id:
        q = q.where(SupportTicket.branch_id == principal.effective_branch_id)
    if status:
        q = q.where(SupportTicket.status == status)
    tickets = (await db.execute(q)).scalars().all()
    rooms = {r.id: r for r in (await db.execute(select(Room))).scalars().all()}
    return {
        "items": [
            {
                "id": str(t.id),
                "ticket_no": t.ticket_no,
                "branch_id": str(t.branch_id),
                "room_id": str(t.room_id),
                "room_name_en": rooms[t.room_id].name_en if t.room_id in rooms else "Room",
                "issue_type": t.issue_type,
                "priority": t.priority,
                "source": t.source,
                "description": t.description,
                "status": t.status,
                "sla_breached": t.sla_breached,
                "acknowledged_at": t.acknowledged_at.isoformat() if t.acknowledged_at else None,
                "resolved_at": t.resolved_at.isoformat() if t.resolved_at else None,
                "created_at": t.created_at.isoformat(),
            }
            for t in tickets
        ]
    }


@router.post("/support/tickets")
async def create_staff_ticket(
    body: StaffTicketCreate,
    principal: Principal = Depends(require_permission("support", "create")),
    db: AsyncSession = Depends(get_db),
):
    room = (await db.execute(select(Room).where(Room.id == body.room_id))).scalar_one_or_none()
    if not room:
        raise not_found("Room not found")
    t = await create_support_ticket(
        db,
        branch_id=room.branch_id,
        room_id=room.id,
        booking_id=body.booking_id,
        issue_type=body.issue_type,
        description=body.description,
        source="admin",
        actor_name=principal.user.full_name,
    )
    await db.commit()
    return {"id": str(t.id), "ticket_no": t.ticket_no, "status": t.status}


@router.post("/support/tickets/{ticket_id}/action")
async def action_support_ticket(
    ticket_id: uuid.UUID,
    body: TicketActionRequest,
    principal: Principal = Depends(require_permission("support", "process")),
    db: AsyncSession = Depends(get_db),
):
    ticket = (await db.execute(select(SupportTicket).where(SupportTicket.id == ticket_id))).scalar_one_or_none()
    if not ticket:
        raise not_found("Support ticket not found")
    await update_ticket_status(db, ticket=ticket, action=body.action, actor=principal.user, notes=body.notes)
    await db.commit()
    return {"id": str(ticket.id), "ticket_no": ticket.ticket_no, "status": ticket.status}


@router.post("/support/sla-sweep")
async def run_sla_and_it_sweep(
    principal: Principal = Depends(require_permission("support", "process")),
    db: AsyncSession = Depends(get_db),
):
    affected = await run_it_tech_check_and_sla_sweep(db)
    await db.commit()
    return {"affected": affected}


# ── M09 DIGITAL SIGNAGE ─────────────────────────────────────────────────────────
class SignageDeviceCreate(BaseModel):
    branch_id: uuid.UUID | None = None
    room_id: uuid.UUID | None = None
    device_name: str
    device_type: str = "door_tablet"


class SignageAnnouncementCreate(BaseModel):
    branch_id: uuid.UUID | None = None
    title_en: str
    title_kh: str = ""
    body_en: str = ""
    body_kh: str = ""


@router.get("/signage/devices")
async def list_signage_devices(
    principal: Principal = Depends(require_permission("signage", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(SignageDevice).order_by(SignageDevice.device_name)
    if principal.effective_branch_id:
        q = q.where(SignageDevice.branch_id == principal.effective_branch_id)
    devs = (await db.execute(q)).scalars().all()
    rooms = {r.id: r for r in (await db.execute(select(Room))).scalars().all()}
    branches = {b.id: b for b in (await db.execute(select(Branch))).scalars().all()}
    return {
        "items": [
            {
                "id": str(d.id),
                "branch_id": str(d.branch_id),
                "branch_code": branches[d.branch_id].code if d.branch_id in branches else "",
                "room_id": str(d.room_id) if d.room_id else None,
                "room_name_en": rooms[d.room_id].name_en if d.room_id and d.room_id in rooms else "Lobby TV",
                "device_name": d.device_name,
                "device_type": d.device_type,
                "status": d.status,
                "battery_pct": d.battery_pct,
                "last_heartbeat_at": d.last_heartbeat_at.isoformat() if d.last_heartbeat_at else None,
            }
            for d in devs
        ]
    }


@router.post("/signage/devices")
async def create_signage_device(
    body: SignageDeviceCreate,
    principal: Principal = Depends(require_permission("signage", "create")),
    db: AsyncSession = Depends(get_db),
):
    bid = principal.effective_branch_id or body.branch_id or (await db.execute(select(Branch.id).limit(1))).scalar_one()
    dev = SignageDevice(
        branch_id=bid,
        room_id=body.room_id,
        device_name=body.device_name,
        device_type=body.device_type,
        device_token=generate_secure_token(24),
        status="online",
        last_heartbeat_at=datetime.now(timezone.utc),
        battery_pct=100,
    )
    db.add(dev)
    await db.commit()
    return {"id": str(dev.id), "device_token": dev.device_token}


@router.post("/signage/devices/{device_id}/heartbeat")
async def signage_heartbeat(device_id: uuid.UUID, battery_pct: int | None = 100, db: AsyncSession = Depends(get_db)):
    dev = (await db.execute(select(SignageDevice).where(SignageDevice.id == device_id))).scalar_one_or_none()
    if not dev:
        raise not_found("Signage device not found")
    now = datetime.now(timezone.utc)
    dev.status = "online"
    dev.last_heartbeat_at = now
    dev.battery_pct = battery_pct
    db.add(SignageHeartbeat(device_id=dev.id, battery_pct=battery_pct))
    await db.commit()
    return {"status": "online", "recorded_at": now.isoformat()}


@router.get("/signage/announcements")
async def list_signage_announcements(
    principal: Principal = Depends(require_permission("signage", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(SignageAnnouncement).order_by(desc(SignageAnnouncement.created_at))
    if principal.effective_branch_id:
        q = q.where(SignageAnnouncement.branch_id == principal.effective_branch_id)
    anns = (await db.execute(q)).scalars().all()
    return {
        "items": [
            {
                "id": str(a.id),
                "branch_id": str(a.branch_id),
                "title_en": a.title_en,
                "title_kh": a.title_kh,
                "body_en": a.body_en,
                "body_kh": a.body_kh,
                "is_active": a.is_active,
            }
            for a in anns
        ]
    }


@router.post("/signage/announcements")
async def create_signage_announcement(
    body: SignageAnnouncementCreate,
    principal: Principal = Depends(require_permission("signage", "create")),
    db: AsyncSession = Depends(get_db),
):
    bid = principal.effective_branch_id or body.branch_id or (await db.execute(select(Branch.id).limit(1))).scalar_one()
    ann = SignageAnnouncement(
        branch_id=bid,
        title_en=body.title_en,
        title_kh=body.title_kh,
        body_en=body.body_en,
        body_kh=body.body_kh,
    )
    db.add(ann)
    await db.commit()
    return {"id": str(ann.id), "title_en": ann.title_en}
