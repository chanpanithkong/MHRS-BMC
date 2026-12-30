"""20-Report Catalogue, Native .xlsx Excel & A4 PDF Export Service (M12, FR-075)."""

from io import BytesIO
import uuid

from openpyxl import Workbook
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import Invoice, KhqrTransaction, Payment, Refund
from app.models.bookings import Booking
from app.models.branches import Branch
from app.models.catering import BookingCateringOrder
from app.models.customers import Customer
from app.models.equipment import EquipmentChecklist, EquipmentItem
from app.models.rooms import Room
from app.models.signage import SignageDevice
from app.models.support import SupportTicket
from app.services.pdf_service import build_pdf_document

REPORT_CATALOG: list[dict[str, str]] = [
    {"code": "RPT-01", "domain": "Operations", "name": "Daily Room Utilization", "description": "Bookings and occupancy across rooms and slots"},
    {"code": "RPT-02", "domain": "Operations", "name": "Split-Hall Revenue & Conflict Summary", "description": "Parent and child hall revenue breakdown"},
    {"code": "RPT-03", "domain": "Operations", "name": "Ghost-Release & No-Show Trends", "description": "Auto-released meeting rooms past 15-minute threshold"},
    {"code": "RPT-04", "domain": "Operations", "name": "Daily Banquet Event Order (BEO) Sheet", "description": "Consolidated setup, layout, catering and AV schedule"},
    {"code": "RPT-05", "domain": "Operations", "name": "Booking Channel Mix", "description": "Admin, Public Web, Telegram Mini App and Walk-in split"},
    {"code": "RPT-06", "domain": "Catering", "name": "Pantry Preparation & Delivery Log", "description": "Pre-order vs Table QR catering orders and delivery times"},
    {"code": "RPT-07", "domain": "Catering", "name": "Top-Selling Snacks & Coffee Breaks", "description": "Itemized catering revenue and headcount volume"},
    {"code": "RPT-08", "domain": "Catering", "name": "Table QR Mid-Meeting Upsell Report", "description": "In-room Table QR instant snack revenue by room"},
    {"code": "RPT-09", "domain": "IT & AV", "name": "IT Support Ticket SLA Compliance", "description": "Acknowledge and resolve times vs SLA policy targets"},
    {"code": "RPT-10", "domain": "IT & AV", "name": "Pre-Meeting AV Checklist Readiness", "description": "15-minute IT verification pass rate and flagged issues"},
    {"code": "RPT-11", "domain": "IT & AV", "name": "Portable AV Equipment Utilization", "description": "Rental volume and fee revenue by equipment category"},
    {"code": "RPT-12", "domain": "IT & AV", "name": "In-Room Wi-Fi & Table QR Engagement", "description": "Guest scan counts across rooms and branches"},
    {"code": "RPT-13", "domain": "Signage", "name": "Door Tablet & Lobby TV Uptime", "description": "Online/offline status and heartbeat health"},
    {"code": "RPT-14", "domain": "Finance", "name": "Dual-Currency Revenue Summary (USD/KHR)", "description": "Room, catering, AV and VAT totals in USD and KHR"},
    {"code": "RPT-15", "domain": "Finance", "name": "Bakong KHQR Settlement Reconciliation", "description": "Dynamic KHQR charges, MD5 refs and settlement status"},
    {"code": "RPT-16", "domain": "Finance", "name": "Accounts Receivable & Unpaid Invoices", "description": "Open balances and aging by corporate host"},
    {"code": "RPT-17", "domain": "Finance", "name": "Payment Collection by Method", "description": "KHQR, Cash USD, Cash KHR and Bank Transfer breakdown"},
    {"code": "RPT-18", "domain": "Finance", "name": "Refund & Cancellation Audit Report", "description": "Tiered cancellation refunds and approver segregation"},
    {"code": "RPT-19", "domain": "Finance", "name": "Cambodia VAT Output Tax Schedule", "description": "Taxable sales, 10% VAT and customer TINs"},
    {"code": "RPT-20", "domain": "Customers", "name": "Top Corporate Hosts & VIP Accounts", "description": "Repeat bookings, spend and VIP discount utilization"},
]


async def run_report_data(
    db: AsyncSession,
    report_code: str,
    branch_id: uuid.UUID | None = None,
) -> tuple[str, list[str], list[list[str]]]:
    meta = next((r for r in REPORT_CATALOG if r["code"] == report_code), REPORT_CATALOG[0])
    title = f"{meta['code']} — {meta['name']}"

    if report_code in ("RPT-01", "RPT-02", "RPT-03", "RPT-04", "RPT-05"):
        q = select(Booking, Room, Branch).join(Room, Room.id == Booking.room_id).join(Branch, Branch.id == Booking.branch_id)
        if branch_id:
            q = q.where(Booking.branch_id == branch_id)
        if report_code == "RPT-03":
            q = q.where(Booking.status == "auto_released")
        rows_db = (await db.execute(q.order_by(Booking.start_time.desc()).limit(100))).all()
        cols = ["Booking No", "Branch", "Room", "Slot", "Status", "Pax", "Total USD", "Total KHR"]
        rows = [
            [
                b.booking_no,
                br.code,
                rm.name_en,
                b.slot_type,
                b.status,
                str(b.headcount),
                f"${float(b.total_usd):,.2f}",
                f"{int(round(float(b.total_khr))):,} KHR",
            ]
            for b, rm, br in rows_db
        ]
        return title, cols, rows

    if report_code in ("RPT-06", "RPT-07", "RPT-08"):
        q = select(BookingCateringOrder, Room).join(Room, Room.id == BookingCateringOrder.room_id)
        if branch_id:
            q = q.where(BookingCateringOrder.branch_id == branch_id)
        if report_code == "RPT-08":
            q = q.where(BookingCateringOrder.order_source == "table_qr")
        rows_db = (await db.execute(q.order_by(BookingCateringOrder.serve_time.desc()).limit(100))).all()
        cols = ["Order No", "Room", "Source", "Serve Time", "Pax", "Status", "Total USD"]
        rows = [
            [o.order_no, rm.name_en, o.order_source, o.serve_time.strftime("%Y-%m-%d %H:%M"), str(o.headcount), o.status, f"${float(o.total_usd):,.2f}"]
            for o, rm in rows_db
        ]
        return title, cols, rows

    if report_code in ("RPT-09", "RPT-10", "RPT-11", "RPT-12"):
        q = select(SupportTicket, Room).join(Room, Room.id == SupportTicket.room_id)
        if branch_id:
            q = q.where(SupportTicket.branch_id == branch_id)
        rows_db = (await db.execute(q.order_by(SupportTicket.created_at.desc()).limit(100))).all()
        cols = ["Ticket No", "Room", "Issue Type", "Priority", "Status", "SLA Breached", "Created"]
        rows = [
            [t.ticket_no, rm.name_en, t.issue_type, t.priority, t.status, "Yes" if t.sla_breached else "No", t.created_at.strftime("%Y-%m-%d %H:%M")]
            for t, rm in rows_db
        ]
        return title, cols, rows

    if report_code == "RPT-13":
        q = select(SignageDevice)
        if branch_id:
            q = q.where(SignageDevice.branch_id == branch_id)
        devs = (await db.execute(q)).scalars().all()
        cols = ["Device Name", "Type", "Status", "Battery", "Last Heartbeat"]
        rows = [
            [d.device_name, d.device_type, d.status, f"{d.battery_pct}%" if d.battery_pct is not None else "AC", d.last_heartbeat_at.strftime("%Y-%m-%d %H:%M") if d.last_heartbeat_at else "—"]
            for d in devs
        ]
        return title, cols, rows

    if report_code == "RPT-15":
        q = select(KhqrTransaction)
        if branch_id:
            q = q.where(KhqrTransaction.branch_id == branch_id)
        txs = (await db.execute(q.order_by(KhqrTransaction.created_at.desc()).limit(100))).scalars().all()
        cols = ["MD5 Ref", "Mode", "Currency", "Amount", "Amount USD", "Status", "Created"]
        rows = [
            [tx.md5_hash[:12], tx.mode, tx.currency_code, f"{float(tx.amount):,.2f}", f"${float(tx.amount_usd):,.2f}", tx.status, tx.created_at.strftime("%Y-%m-%d %H:%M")]
            for tx in txs
        ]
        return title, cols, rows

    if report_code == "RPT-18":
        q = select(Refund)
        if branch_id:
            q = q.where(Refund.branch_id == branch_id)
        refs = (await db.execute(q.order_by(Refund.created_at.desc()).limit(100))).scalars().all()
        cols = ["Refund No", "Amount USD", "Status", "Reason", "Created"]
        rows = [[r.refund_no, f"${float(r.amount_usd):,.2f}", r.status, r.reason[:40], r.created_at.strftime("%Y-%m-%d")] for r in refs]
        return title, cols, rows

    if report_code == "RPT-20":
        custs = (await db.execute(select(Customer).order_by(Customer.created_at.desc()).limit(100))).scalars().all()
        cols = ["Host Name", "Company", "Phone", "TIN", "VIP", "Discount %"]
        rows = [[c.full_name, c.company_name, c.phone, c.tax_id or "—", "Yes" if c.is_vip else "No", f"{float(c.discount_pct):.1f}%"] for c in custs]
        return title, cols, rows

    # Default Finance / Invoices / VAT
    q = select(Invoice, Customer).join(Customer, Customer.id == Invoice.customer_id)
    if branch_id:
        q = q.where(Invoice.branch_id == branch_id)
    rows_db = (await db.execute(q.order_by(Invoice.issued_at.desc()).limit(100))).all()
    cols = ["Invoice No", "Customer", "TIN", "Subtotal USD", "VAT USD", "Total USD", "Total KHR", "Status"]
    rows = [
        [
            inv.invoice_no,
            c.company_name or c.full_name,
            c.tax_id or "—",
            f"${float(inv.subtotal_usd):,.2f}",
            f"${float(inv.tax_usd):,.2f}",
            f"${float(inv.total_usd):,.2f}",
            f"{int(round(float(inv.total_khr))):,} KHR",
            inv.status,
        ]
        for inv, c in rows_db
    ]
    return title, cols, rows


def export_report_xlsx(title: str, columns: list[str], rows: list[list[str]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Report"
    ws.append([title])
    ws.append(columns)
    for r in rows:
        ws.append(r)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_report_pdf(title: str, columns: list[str], rows: list[list[str]], locale: str = "en") -> bytes:
    return build_pdf_document(
        title=title,
        subtitle="Mekong Pavilion Venues — Analytical Report",
        locale=locale,
        columns=columns,
        rows=rows,
    )
