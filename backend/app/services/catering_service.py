"""Catering & Pantry Service — lead_time_mins, min_qty, 30-min pantry Telegram alerts (BR-CAT-01..04)."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import not_found, unprocessable
from app.models.bookings import Booking
from app.models.branches import Branch
from app.models.catering import BookingCateringItem, BookingCateringOrder, CateringItem, PantryPrepLog
from app.models.rooms import Room
from app.models.system import ArqJobRun, Notification, NotificationDelivery
from app.services.numbering_service import get_default_tax_code, next_document_number


async def create_catering_order(
    db: AsyncSession,
    *,
    branch_id: uuid.UUID,
    room_id: uuid.UUID,
    booking_id: uuid.UUID | None,
    order_source: str,
    serve_time: datetime,
    headcount: int,
    dietary_notes: str,
    items: list[dict],
    now: datetime | None = None,
) -> BookingCateringOrder:
    if not items:
        raise unprocessable("EMPTY_ORDER", "Catering order must include at least one item")

    current_time = now or datetime.now(timezone.utc)
    if serve_time.tzinfo is None:
        serve_time = serve_time.replace(tzinfo=timezone.utc)
    minutes_until_serve = (serve_time - current_time).total_seconds() / 60.0

    item_ids = [uuid.UUID(str(i["catering_item_id"])) for i in items]
    catalog_rows = (
        await db.execute(select(CateringItem).where(CateringItem.id.in_(item_ids)))
    ).scalars().all()
    catalog_map = {c.id: c for c in catalog_rows}

    subtotal = Decimal("0.00")
    line_records: list[BookingCateringItem] = []
    violations: list[dict] = []

    for req_item in items:
        cid = uuid.UUID(str(req_item["catering_item_id"]))
        qty = int(req_item.get("qty", 1))
        cat = catalog_map.get(cid)
        if not cat or not cat.is_available:
            raise not_found(f"Catering item {cid} not found or unavailable")
        if order_source == "table_qr" and not cat.table_qr_enabled:
            violations.append({"code": cat.code, "reason": "Not enabled for instant Table QR ordering"})
        if qty < cat.min_qty:
            violations.append({"code": cat.code, "min_qty": cat.min_qty, "requested": qty})
        if order_source == "pre_order" and minutes_until_serve < cat.lead_time_mins:
            violations.append(
                {
                    "code": cat.code,
                    "lead_time_mins": cat.lead_time_mins,
                    "minutes_until_serve": round(minutes_until_serve, 1),
                }
            )
        line_total = (Decimal(qty) * Decimal(cat.unit_price_usd)).quantize(Decimal("0.01"))
        subtotal += line_total
        line_records.append(
            BookingCateringItem(
                catering_item_id=cat.id,
                item_name_en=cat.name_en,
                qty=qty,
                unit_price_usd=Decimal(cat.unit_price_usd),
                line_total_usd=line_total,
            )
        )

    if violations:
        raise unprocessable(
            "LEAD_TIME_VIOLATION",
            "One or more catering items violated lead-time or minimum-quantity rules",
            {"violations": violations},
        )

    _, tax_rate_pct = await get_default_tax_code(db)
    tax_usd = (subtotal * tax_rate_pct / Decimal("100")).quantize(Decimal("0.01"))
    total_usd = (subtotal + tax_usd).quantize(Decimal("0.01"))

    order_no = await next_document_number(db, "CAT")
    order = BookingCateringOrder(
        order_no=order_no,
        branch_id=branch_id,
        booking_id=booking_id,
        room_id=room_id,
        order_source=order_source,
        serve_time=serve_time,
        headcount=headcount,
        dietary_notes=dietary_notes,
        status="pending",
        payment_status="billed_to_booking" if booking_id else "pending_khqr",
        subtotal_usd=subtotal,
        tax_usd=tax_usd,
        total_usd=total_usd,
    )
    db.add(order)
    await db.flush()

    for lr in line_records:
        lr.catering_order_id = order.id
        db.add(lr)

    # Sync booking catering_fee_usd if linked to a booking
    if booking_id:
        bkg = (await db.execute(select(Booking).where(Booking.id == booking_id))).scalar_one_or_none()
        if bkg:
            bkg.catering_fee_usd = (Decimal(bkg.catering_fee_usd) + subtotal).quantize(Decimal("0.01"))
            base_sub = Decimal(bkg.room_fee_usd) + Decimal(bkg.catering_fee_usd) + Decimal(bkg.equipment_fee_usd) - Decimal(bkg.discount_usd)
            bkg.tax_usd = (base_sub * tax_rate_pct / Decimal("100")).quantize(Decimal("0.01"))
            bkg.total_usd = (base_sub + bkg.tax_usd).quantize(Decimal("0.01"))
            bkg.total_khr = (bkg.total_usd * Decimal(bkg.exchange_rate)).quantize(Decimal("1"))

    # Instant Table QR orders fire Telegram pantry alert immediately (BR-CAT-03)
    if order_source == "table_qr":
        await dispatch_pantry_alert(db, order)

    await db.flush()
    return order


async def dispatch_pantry_alert(db: AsyncSession, order: BookingCateringOrder) -> None:
    if order.pantry_alert_sent_at is not None:
        return
    room = (await db.execute(select(Room).where(Room.id == order.room_id))).scalar_one_or_none()
    branch = (await db.execute(select(Branch).where(Branch.id == order.branch_id))).scalar_one_or_none()
    target = branch.telegram_pantry_group_id if branch and branch.telegram_pantry_group_id else "branch-pantry-group"
    rname = room.name_en if room else str(order.room_id)
    order.pantry_alert_sent_at = datetime.now(timezone.utc)
    db.add(
        NotificationDelivery(
            branch_id=order.branch_id,
            channel="telegram",
            target=target,
            template_code="PANTRY_PREP_ALERT",
            payload_text=f"Pantry Alert [{order.order_no}] {rname} ({order.order_source}) | Pax: {order.headcount} | Notes: {order.dietary_notes or 'None'}",
            status="sent",
        )
    )
    db.add(
        Notification(
            branch_id=order.branch_id,
            category="catering",
            title=f"Pantry Prep: {order.order_no}",
            message=f"{rname} — {order.order_source.replace('_', ' ')} order for {order.headcount} guests.",
            link_url="/pantry",
        )
    )


async def run_pantry_alert_sweep(db: AsyncSession, now: datetime | None = None) -> int:
    """Send 30-minute pantry Telegram alerts for upcoming pre-orders (BR-CAT-03)."""
    current_time = now or datetime.now(timezone.utc)
    started = datetime.now(timezone.utc)
    horizon = current_time + timedelta(minutes=30)

    orders = (
        await db.execute(
            select(BookingCateringOrder).where(
                BookingCateringOrder.status == "pending",
                BookingCateringOrder.pantry_alert_sent_at.is_(None),
                BookingCateringOrder.serve_time <= horizon,
            )
        )
    ).scalars().all()

    count = 0
    for o in orders:
        await dispatch_pantry_alert(db, o)
        count += 1

    db.add(
        ArqJobRun(
            job_name="pantry_prep_alert",
            status="completed",
            affected_count=count,
            detail=f"Dispatched {count} pantry alerts",
            started_at=started,
            finished_at=datetime.now(timezone.utc),
        )
    )
    await db.flush()
    return count


async def transition_catering_status(
    db: AsyncSession,
    *,
    order: BookingCateringOrder,
    new_status: str,
    actor_id: uuid.UUID | None,
    notes: str = "",
) -> BookingCateringOrder:
    allowed = {
        "pending": {"preparing", "cancelled"},
        "preparing": {"delivered", "cancelled"},
        "delivered": set(),
        "cancelled": set(),
    }
    if new_status not in allowed.get(order.status, set()):
        raise unprocessable("INVALID_STATE", f"Cannot transition catering order from {order.status} to {new_status}")
    prev = order.status
    order.status = new_status
    if new_status == "cancelled":
        order.cancel_reason = notes
    db.add(
        PantryPrepLog(
            catering_order_id=order.id,
            from_status=prev,
            to_status=new_status,
            actor_id=actor_id,
            notes=notes,
        )
    )
    await db.flush()
    return order
