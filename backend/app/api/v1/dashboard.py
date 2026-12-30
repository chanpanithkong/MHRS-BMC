from datetime import datetime, timedelta, timezone
from decimal import Decimal
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import Principal, get_current_principal, require_permission
from app.models.billing import Invoice
from app.models.bookings import Booking
from app.models.branches import Branch
from app.models.catering import BookingCateringOrder
from app.models.equipment import EquipmentChecklist
from app.models.rooms import Room
from app.models.support import SupportTicket
from app.models.system import Notification
from app.services.numbering_service import get_effective_exchange_rate

router = APIRouter(tags=["Dashboard & Notifications"])


@router.get("/dashboard/summary")
async def dashboard_summary(
    period: str = Query(default="MTD", pattern="^(TODAY|7D|MTD|YTD)$"),
    principal: Principal = Depends(require_permission("dashboard", "view")),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    if period == "TODAY":
        since = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == "7D":
        since = now - timedelta(days=7)
    elif period == "YTD":
        since = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    else:
        since = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    branch_id = principal.effective_branch_id
    ex_rate = await get_effective_exchange_rate(db, branch_id)

    bq = select(Booking)
    rq = select(Room).where(Room.is_active.is_(True))
    cq = select(BookingCateringOrder)
    tq = select(SupportTicket)
    iq = select(Invoice).where(Invoice.status != "cancelled")
    chk_q = select(EquipmentChecklist).where(EquipmentChecklist.status == "pending")

    if branch_id:
        bq = bq.where(Booking.branch_id == branch_id)
        rq = rq.where(Room.branch_id == branch_id)
        cq = cq.where(BookingCateringOrder.branch_id == branch_id)
        tq = tq.where(SupportTicket.branch_id == branch_id)
        iq = iq.where(Invoice.branch_id == branch_id)
        chk_q = chk_q.where(EquipmentChecklist.branch_id == branch_id)

    all_bookings = (await db.execute(bq.order_by(desc(Booking.start_time)))).scalars().all()
    rooms = (await db.execute(rq.order_by(Room.code))).scalars().all()
    catering_orders = (await db.execute(cq.order_by(BookingCateringOrder.serve_time))).scalars().all()
    tickets = (await db.execute(tq.order_by(desc(SupportTicket.created_at)))).scalars().all()
    invoices = (await db.execute(iq)).scalars().all()
    pending_checklists = (await db.execute(chk_q)).scalars().all()

    def _aware(dt: datetime) -> datetime:
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)

    period_bookings = [b for b in all_bookings if _aware(b.start_time) >= since and b.status != "cancelled"]
    period_invoices = [i for i in invoices if _aware(i.issued_at) >= since]

    gross_revenue_usd = sum((Decimal(i.total_usd) for i in period_invoices), Decimal("0.00"))
    gross_revenue_khr = (gross_revenue_usd * ex_rate).quantize(Decimal("1"))

    room_rev = sum((Decimal(b.room_fee_usd) for b in period_bookings), Decimal("0.00"))
    catering_rev = sum((Decimal(b.catering_fee_usd) for b in period_bookings), Decimal("0.00"))
    equip_rev = sum((Decimal(b.equipment_fee_usd) for b in period_bookings), Decimal("0.00"))

    pending_pantry = sum(1 for c in catering_orders if c.status in ("pending", "preparing"))
    open_tickets = sum(1 for t in tickets if t.status in ("open", "in_progress"))

    occupied_rooms = sum(1 for r in rooms if r.status == "occupied")
    occupancy_pct = round((occupied_rooms / max(1, len(rooms))) * 100, 1)
    if occupancy_pct == 0 and period_bookings:
        occupancy_pct = min(94.0, round((len(period_bookings) / max(1, len(rooms) * 3)) * 100, 1))

    # Build 6-month dual-series trend chart (Revenue USD vs Bookings count)
    months: dict[str, dict] = {}
    for m_offset in range(5, -1, -1):
        d = (now.replace(day=1) - timedelta(days=m_offset * 30))
        key = d.strftime("%b %Y")
        months[key] = {"label": d.strftime("%b"), "revenue_usd": 0.0, "bookings": 0, "catering_usd": 0.0}

    for b in all_bookings:
        if b.status == "cancelled":
            continue
        key = _aware(b.start_time).strftime("%b %Y")
        if key in months:
            months[key]["revenue_usd"] = round(months[key]["revenue_usd"] + float(b.total_usd), 2)
            months[key]["catering_usd"] = round(months[key]["catering_usd"] + float(b.catering_fee_usd), 2)
            months[key]["bookings"] += 1

    # Slot utilization bars
    slot_counts = {"morning": 0, "afternoon": 0, "evening": 0, "full_day": 0, "hourly": 0}
    for b in period_bookings:
        if b.slot_type in slot_counts:
            slot_counts[b.slot_type] += 1

    room_map = {r.id: r for r in rooms}
    recent_bookings = [
        {
            "id": str(b.id),
            "booking_no": b.booking_no,
            "event_title": b.event_title,
            "room_name": room_map[b.room_id].name_en if b.room_id in room_map else "Hall",
            "slot_type": b.slot_type,
            "start_time": b.start_time.isoformat(),
            "headcount": b.headcount,
            "status": b.status,
            "payment_status": b.payment_status,
            "total_usd": float(b.total_usd),
            "total_khr": float(b.total_khr),
        }
        for b in all_bookings[:8]
    ]

    live_rooms = [
        {
            "id": str(r.id),
            "code": r.code,
            "name_en": r.name_en,
            "name_kh": r.name_kh,
            "floor": r.floor,
            "capacity": r.capacity,
            "status": r.status,
            "is_split_hall": r.parent_room_id is not None or any(x.parent_room_id == r.id for x in rooms),
            "qr_token": r.qr_token,
        }
        for r in rooms
    ]

    alerts = []
    for t in [x for x in tickets if x.status != "resolved"][:4]:
        rm = room_map.get(t.room_id)
        alerts.append(
            {
                "type": "support",
                "title": f"{t.ticket_no} — {t.issue_type.replace('_', ' ').title()}",
                "subtitle": f"{rm.name_en if rm else 'Room'} • {t.status}",
                "severity": "danger" if t.sla_breached else "warning",
                "link": "/support",
            }
        )
    for c in [x for x in catering_orders if x.status in ("pending", "preparing")][:4]:
        rm = room_map.get(c.room_id)
        alerts.append(
            {
                "type": "pantry",
                "title": f"{c.order_no} — {c.order_source.replace('_', ' ').title()}",
                "subtitle": f"{rm.name_en if rm else 'Room'} • {c.headcount} pax",
                "severity": "info",
                "link": "/pantry",
            }
        )

    return {
        "period": period,
        "exchange_rate_khr": float(ex_rate),
        "kpis": {
            "bookings_count": len(period_bookings),
            "occupancy_pct": occupancy_pct,
            "revenue_usd": float(gross_revenue_usd),
            "revenue_khr": float(gross_revenue_khr),
            "pending_pantry": pending_pantry,
            "open_tickets": open_tickets,
            "pending_it_checks": len(pending_checklists),
        },
        "trend": list(months.values()),
        "revenue_mix": [
            {"name": "Venue & Split Halls", "value": round(float(room_rev), 2)},
            {"name": "Snacks & Catering", "value": round(float(catering_rev), 2)},
            {"name": "AV & Equipment", "value": round(float(equip_rev), 2)},
        ],
        "slot_utilization": [
            {"slot": k.replace("_", " ").title(), "count": v} for k, v in slot_counts.items()
        ],
        "live_rooms": live_rooms,
        "recent_bookings": recent_bookings,
        "alerts": alerts,
    }


@router.get("/notifications")
async def list_notifications(
    principal: Principal = Depends(get_current_principal),
    db: AsyncSession = Depends(get_db),
):
    q = select(Notification).order_by(desc(Notification.created_at)).limit(25)
    if principal.effective_branch_id:
        q = q.where((Notification.branch_id == principal.effective_branch_id) | (Notification.branch_id.is_(None)))
    items = (await db.execute(q)).scalars().all()
    return {
        "unread_count": sum(1 for n in items if not n.is_read),
        "items": [
            {
                "id": str(n.id),
                "category": n.category,
                "title": n.title,
                "message": n.message,
                "link_url": n.link_url,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in items
        ],
    }


@router.post("/notifications/read-all")
async def mark_all_notifications_read(
    principal: Principal = Depends(get_current_principal),
    db: AsyncSession = Depends(get_db),
):
    q = select(Notification).where(Notification.is_read.is_(False))
    if principal.effective_branch_id:
        q = q.where((Notification.branch_id == principal.effective_branch_id) | (Notification.branch_id.is_(None)))
    items = (await db.execute(q)).scalars().all()
    for n in items:
        n.is_read = True
    await db.commit()
    return {"marked_read": len(items)}
