"""IT Support, 1-Tap Table QR Tickets, Telegram Inline Resolution & 15-Min Pre-Meeting Checks (BR-EQP-03, BR-SUP-02..03)."""

from datetime import datetime, timedelta, timezone
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import forbidden, unprocessable
from app.models.bookings import Booking
from app.models.branches import Branch
from app.models.equipment import BookingEquipment, EquipmentChecklist, EquipmentItem
from app.models.iam import User
from app.models.rooms import Room
from app.models.support import SlaPolicy, SupportTicket, SupportTicketEvent
from app.models.system import ArqJobRun, Notification, NotificationDelivery
from app.services.numbering_service import next_document_number


async def create_support_ticket(
    db: AsyncSession,
    *,
    branch_id: uuid.UUID,
    room_id: uuid.UUID,
    booking_id: uuid.UUID | None,
    issue_type: str,
    description: str = "",
    source: str = "table_qr",
    actor_name: str = "Guest (Table QR)",
) -> SupportTicket:
    ticket_no = await next_document_number(db, "TKT")
    priority = "urgent" if issue_type in ("av_issue", "wifi") else "high"
    ticket = SupportTicket(
        ticket_no=ticket_no,
        branch_id=branch_id,
        room_id=room_id,
        booking_id=booking_id,
        issue_type=issue_type,
        priority=priority,
        source=source,
        description=description or f"1-tap {issue_type.replace('_', ' ')} assistance requested",
        status="open",
        telegram_message_id=f"tg-{uuid.uuid4().hex[:10]}",
    )
    db.add(ticket)
    await db.flush()

    db.add(
        SupportTicketEvent(
            ticket_id=ticket.id,
            event_type="created",
            actor_name=actor_name,
            notes=ticket.description,
        )
    )

    room = (await db.execute(select(Room).where(Room.id == room_id))).scalar_one_or_none()
    branch = (await db.execute(select(Branch).where(Branch.id == branch_id))).scalar_one_or_none()
    rname = room.name_en if room else str(room_id)
    if issue_type == "catering_issue":
        target = branch.telegram_pantry_group_id if branch and branch.telegram_pantry_group_id else "branch-pantry-group"
    else:
        target = branch.telegram_it_group_id if branch and branch.telegram_it_group_id else "branch-it-group"

    db.add(
        NotificationDelivery(
            branch_id=branch_id,
            channel="telegram",
            target=target,
            template_code="SUPPORT_TICKET_ALERT",
            payload_text=f"[{ticket_no}] {rname}: {issue_type} — {ticket.description} [Acknowledge | Resolved]",
            status="sent",
        )
    )
    db.add(
        Notification(
            branch_id=branch_id,
            category="support",
            title=f"Tech Help {ticket_no} ({rname})",
            message=f"{issue_type.replace('_', ' ').title()}: {ticket.description}",
            link_url="/support",
        )
    )
    await db.flush()
    return ticket


async def update_ticket_status(
    db: AsyncSession,
    *,
    ticket: SupportTicket,
    action: str,  # acknowledge | resolve
    actor: User,
    notes: str = "",
) -> SupportTicket:
    if actor.role_code != "hq_admin" and actor.branch_id != ticket.branch_id:
        raise forbidden("FORBIDDEN", "Staff member is not assigned to this ticket's branch")

    now = datetime.now(timezone.utc)
    if action == "acknowledge":
        if ticket.status != "open":
            raise unprocessable("INVALID_STATE", f"Ticket is already {ticket.status}")
        ticket.status = "in_progress"
        ticket.assigned_to = actor.id
        ticket.acknowledged_at = now
        ev = "acknowledged"
    elif action == "resolve":
        if ticket.status == "resolved":
            raise unprocessable("INVALID_STATE", "Ticket is already resolved")
        ticket.status = "resolved"
        if not ticket.assigned_to:
            ticket.assigned_to = actor.id
        if not ticket.acknowledged_at:
            ticket.acknowledged_at = now
        ticket.resolved_at = now
        ev = "resolved"
    else:
        raise unprocessable("INVALID_ACTION", f"Unsupported action: {action}")

    db.add(
        SupportTicketEvent(
            ticket_id=ticket.id,
            event_type=ev,
            actor_id=actor.id,
            actor_name=actor.full_name,
            notes=notes or f"{ev.title()} by {actor.full_name}",
        )
    )
    await db.flush()
    return ticket


async def run_it_tech_check_and_sla_sweep(db: AsyncSession, now: datetime | None = None) -> int:
    """Create 15-min IT pre-meeting checklists and flag breached ticket SLAs (BR-EQP-03, BR-SUP-03)."""
    current_time = now or datetime.now(timezone.utc)
    started = datetime.now(timezone.utc)
    horizon = current_time + timedelta(minutes=15)

    # 1) 15-min IT tech checks
    bookings = (
        await db.execute(
            select(Booking).where(
                Booking.status == "confirmed",
                Booking.start_time <= horizon,
                Booking.start_time >= current_time - timedelta(minutes=5),
            )
        )
    ).scalars().all()

    affected = 0
    for b in bookings:
        eq_rows = (
            await db.execute(
                select(BookingEquipment)
                .join(EquipmentItem, EquipmentItem.id == BookingEquipment.equipment_item_id)
                .where(BookingEquipment.booking_id == b.id, EquipmentItem.requires_it_check.is_(True))
            )
        ).scalars().all()
        if not eq_rows:
            continue
        existing = (
            await db.execute(select(EquipmentChecklist).where(EquipmentChecklist.booking_id == b.id))
        ).scalar_one_or_none()
        if not existing:
            chk = EquipmentChecklist(
                branch_id=b.branch_id,
                booking_id=b.id,
                room_id=b.room_id,
                scheduled_check_at=b.start_time - timedelta(minutes=15),
                status="pending",
                alert_sent_at=current_time,
                notes=f"Auto-generated 15-min IT check for {b.booking_no}",
            )
            db.add(chk)
            affected += 1

    # 2) SLA breach check
    policies = {
        p.issue_type: p
        for p in (await db.execute(select(SlaPolicy))).scalars().all()
    }
    open_tickets = (
        await db.execute(
            select(SupportTicket).where(
                SupportTicket.status == "open",
                SupportTicket.sla_breached.is_(False),
            )
        )
    ).scalars().all()

    for t in open_tickets:
        pol = policies.get(t.issue_type)
        esc_mins = pol.escalate_to_manager_mins if pol else 10
        created = t.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        if current_time >= created + timedelta(minutes=esc_mins):
            t.sla_breached = True
            db.add(
                SupportTicketEvent(
                    ticket_id=t.id,
                    event_type="escalated",
                    actor_name="SLA Monitor",
                    notes=f"Escalated to Branch Manager after {esc_mins}m without acknowledgment",
                )
            )
            affected += 1

    db.add(
        ArqJobRun(
            job_name="it_tech_check_alert",
            status="completed",
            affected_count=affected,
            detail=f"Processed {affected} IT checks / SLA escalations",
            started_at=started,
            finished_at=datetime.now(timezone.utc),
        )
    )
    await db.flush()
    return affected
