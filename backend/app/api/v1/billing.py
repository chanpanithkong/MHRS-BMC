"""Billing, Dual-Currency Invoices, Bakong KHQR, Payments, Two-Person Refunds & Accounting Export (M10)."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import uuid

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import Principal, require_permission
from app.core.exceptions import bad_request, not_found, unprocessable
from app.models.billing import (
    AccountingExportBatch,
    Invoice,
    InvoiceItem,
    KhqrTransaction,
    Payment,
    Refund,
)
from app.models.bookings import Booking
from app.models.customers import Customer
from app.services.billing_service import (
    approve_refund,
    build_balanced_journal_batch,
    create_khqr_charge,
    record_payment,
    settle_khqr_transaction,
)
from app.services.numbering_service import next_document_number, write_audit_log
from app.services.pdf_service import build_pdf_document

router = APIRouter(prefix="/billing", tags=["Billing, KHQR & Accounting"])


class PaymentCreateRequest(BaseModel):
    invoice_id: uuid.UUID
    payment_method_code: str = "cash_usd"  # bakong_khqr|cash_usd|cash_khr|bank_transfer|corporate_credit
    currency_code: str = "USD"
    amount_tendered: Decimal
    reference_no: str = ""


class PaymentVoidRequest(BaseModel):
    reason: str


class KhqrCreateRequest(BaseModel):
    invoice_id: uuid.UUID
    currency_code: str = "USD"
    amount_usd: Decimal | None = None


class RefundCreateRequest(BaseModel):
    booking_id: uuid.UUID
    payment_id: uuid.UUID | None = None
    amount_usd: Decimal
    reason: str


@router.get("/invoices")
async def list_invoices(
    principal: Principal = Depends(require_permission("billing", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(Invoice).order_by(desc(Invoice.issued_at)).limit(150)
    if principal.effective_branch_id:
        q = q.where(Invoice.branch_id == principal.effective_branch_id)
    invs = (await db.execute(q)).scalars().all()
    customers = {c.id: c for c in (await db.execute(select(Customer))).scalars().all()}
    bookings = {b.id: b for b in (await db.execute(select(Booking))).scalars().all()}
    return {
        "items": [
            {
                "id": str(i.id),
                "invoice_no": i.invoice_no,
                "booking_no": bookings[i.booking_id].booking_no if i.booking_id and i.booking_id in bookings else "",
                "customer_name": customers[i.customer_id].company_name or customers[i.customer_id].full_name if i.customer_id in customers else "",
                "tax_code": i.tax_code,
                "exchange_rate": float(i.exchange_rate),
                "subtotal_usd": float(i.subtotal_usd),
                "tax_usd": float(i.tax_usd),
                "total_usd": float(i.total_usd),
                "total_khr": float(i.total_khr),
                "paid_usd": float(i.paid_usd),
                "balance_usd": float(i.balance_usd),
                "status": i.status,
                "issued_at": i.issued_at.isoformat(),
            }
            for i in invs
        ]
    }


@router.get("/invoices/{invoice_id}/pdf")
async def download_invoice_pdf(
    invoice_id: uuid.UUID,
    locale: str = Query(default="en"),
    principal: Principal = Depends(require_permission("billing", "view")),
    db: AsyncSession = Depends(get_db),
):
    inv = (await db.execute(select(Invoice).where(Invoice.id == invoice_id))).scalar_one_or_none()
    if not inv:
        raise not_found("Invoice not found")
    cust = (await db.execute(select(Customer).where(Customer.id == inv.customer_id))).scalar_one_or_none()
    lines = (await db.execute(select(InvoiceItem).where(InvoiceItem.invoice_id == inv.id))).scalars().all()

    pdf_bytes = build_pdf_document(
        title=f"Tax Invoice {inv.invoice_no}",
        subtitle="Mekong Pavilion Venues — Dual-Currency Venue & Event Invoice (USD / KHR)",
        locale=locale,
        meta_rows=[
            ("Invoice No", inv.invoice_no),
            ("Customer", cust.company_name or cust.full_name if cust else ""),
            ("Customer TIN", cust.tax_id if cust and cust.tax_id else "N/A"),
            ("Exchange Rate", f"1 USD = {int(round(float(inv.exchange_rate))):,} KHR"),
            ("Total USD / KHR", f"${float(inv.total_usd):,.2f} / {int(round(float(inv.total_khr))):,} KHR"),
            ("Paid / Balance", f"${float(inv.paid_usd):,.2f} / ${float(inv.balance_usd):,.2f}"),
        ],
        columns=["Type", "Description", "Qty", "Unit USD", "Line Total USD"],
        rows=[
            [ln.source_type.title(), ln.description_en, f"{float(ln.qty):.0f}", f"${float(ln.unit_price_usd):,.2f}", f"${float(ln.line_total_usd):,.2f}"]
            for ln in lines
        ],
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{inv.invoice_no}.pdf"'},
    )


@router.get("/payments")
async def list_payments(
    principal: Principal = Depends(require_permission("billing", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(Payment).order_by(desc(Payment.paid_at)).limit(150)
    if principal.effective_branch_id:
        q = q.where(Payment.branch_id == principal.effective_branch_id)
    pays = (await db.execute(q)).scalars().all()
    return {
        "items": [
            {
                "id": str(p.id),
                "payment_no": p.payment_no,
                "invoice_id": str(p.invoice_id),
                "payment_method_code": p.payment_method_code,
                "currency_code": p.currency_code,
                "amount_tendered": float(p.amount_tendered),
                "amount_usd": float(p.amount_usd),
                "rounding_khr": float(p.rounding_khr),
                "reference_no": p.reference_no,
                "status": p.status,
                "paid_at": p.paid_at.isoformat(),
            }
            for p in pays
        ]
    }


@router.post("/payments")
async def create_payment(
    body: PaymentCreateRequest,
    principal: Principal = Depends(require_permission("billing", "process")),
    db: AsyncSession = Depends(get_db),
):
    inv = (await db.execute(select(Invoice).where(Invoice.id == body.invoice_id))).scalar_one_or_none()
    if not inv:
        raise not_found("Invoice not found")
    pay = await record_payment(
        db,
        invoice=inv,
        payment_method_code=body.payment_method_code,
        currency_code=body.currency_code,
        amount_tendered=body.amount_tendered,
        reference_no=body.reference_no,
        received_by=principal.user.id,
    )
    await db.commit()
    return {
        "id": str(pay.id),
        "payment_no": pay.payment_no,
        "amount_usd": float(pay.amount_usd),
        "rounding_khr": float(pay.rounding_khr),
        "invoice_status": inv.status,
        "invoice_balance_usd": float(inv.balance_usd),
    }


@router.post("/payments/{payment_id}/void")
async def void_payment(
    payment_id: uuid.UUID,
    body: PaymentVoidRequest,
    principal: Principal = Depends(require_permission("billing", "cancel")),
    db: AsyncSession = Depends(get_db),
):
    pay = (await db.execute(select(Payment).where(Payment.id == payment_id))).scalar_one_or_none()
    if not pay:
        raise not_found("Payment not found")
    if pay.status == "voided":
        raise unprocessable("INVALID_STATE", "Payment is already voided")

    pay.status = "voided"
    pay.void_reason = body.reason
    inv = (await db.execute(select(Invoice).where(Invoice.id == pay.invoice_id))).scalar_one()
    inv.paid_usd = max(Decimal("0.00"), (Decimal(inv.paid_usd) - Decimal(pay.amount_usd)).quantize(Decimal("0.01")))
    inv.balance_usd = (Decimal(inv.total_usd) - inv.paid_usd).quantize(Decimal("0.01"))
    inv.status = "unpaid" if inv.paid_usd <= Decimal("0.00") else "partially_paid"

    await write_audit_log(
        db,
        action="payment.void",
        entity_type="payment",
        entity_id=str(pay.id),
        branch_id=pay.branch_id,
        actor_id=principal.user.id,
        actor_email=principal.user.email,
        after_json={"payment_no": pay.payment_no, "reason": body.reason},
    )
    await db.commit()
    return {"id": str(pay.id), "status": "voided", "invoice_balance_usd": float(inv.balance_usd)}


@router.post("/khqr")
async def generate_khqr(
    body: KhqrCreateRequest,
    principal: Principal = Depends(require_permission("billing", "process")),
    db: AsyncSession = Depends(get_db),
):
    inv = (await db.execute(select(Invoice).where(Invoice.id == body.invoice_id))).scalar_one_or_none()
    if not inv:
        raise not_found("Invoice not found")
    tx = await create_khqr_charge(db, invoice=inv, currency_code=body.currency_code, amount_usd=body.amount_usd)
    await db.commit()
    return {
        "id": str(tx.id),
        "mode": tx.mode,
        "currency_code": tx.currency_code,
        "amount": float(tx.amount),
        "amount_usd": float(tx.amount_usd),
        "qr_payload": tx.qr_payload,
        "md5_hash": tx.md5_hash,
        "status": tx.status,
        "expires_at": tx.expires_at.isoformat(),
    }


@router.post("/khqr/{khqr_id}/simulate")
async def simulate_khqr_staff(
    khqr_id: uuid.UUID,
    principal: Principal = Depends(require_permission("billing", "process")),
    db: AsyncSession = Depends(get_db),
):
    tx = (await db.execute(select(KhqrTransaction).where(KhqrTransaction.id == khqr_id))).scalar_one_or_none()
    if not tx:
        raise not_found("KHQR transaction not found")
    if tx.mode != "sandbox":
        raise bad_request("SANDBOX_ONLY", "Simulation is only allowed in sandbox mode")
    pay = await settle_khqr_transaction(db, tx, actor_id=principal.user.id)
    await db.commit()
    return {"status": "paid", "payment_no": pay.payment_no, "amount_usd": float(pay.amount_usd)}


@router.get("/refunds")
async def list_refunds(
    principal: Principal = Depends(require_permission("billing", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(Refund).order_by(desc(Refund.created_at)).limit(100)
    if principal.effective_branch_id:
        q = q.where(Refund.branch_id == principal.effective_branch_id)
    refs = (await db.execute(q)).scalars().all()
    return {
        "items": [
            {
                "id": str(r.id),
                "refund_no": r.refund_no,
                "booking_id": str(r.booking_id),
                "amount_usd": float(r.amount_usd),
                "reason": r.reason,
                "status": r.status,
                "created_by": str(r.created_by),
                "approved_by": str(r.approved_by) if r.approved_by else None,
                "created_at": r.created_at.isoformat(),
            }
            for r in refs
        ]
    }


@router.post("/refunds")
async def request_refund(
    body: RefundCreateRequest,
    principal: Principal = Depends(require_permission("billing", "create")),
    db: AsyncSession = Depends(get_db),
):
    bkg = (await db.execute(select(Booking).where(Booking.id == body.booking_id))).scalar_one_or_none()
    if not bkg:
        raise not_found("Booking not found")
    ref_no = await next_document_number(db, "REF")
    ref = Refund(
        refund_no=ref_no,
        branch_id=bkg.branch_id,
        booking_id=bkg.id,
        payment_id=body.payment_id,
        amount_usd=body.amount_usd,
        reason=body.reason,
        status="draft",
        created_by=principal.user.id,
    )
    db.add(ref)
    await db.commit()
    return {"id": str(ref.id), "refund_no": ref.refund_no, "status": ref.status}


@router.post("/refunds/{refund_id}/approve")
async def approve_refund_endpoint(
    refund_id: uuid.UUID,
    principal: Principal = Depends(require_permission("billing", "approve")),
    db: AsyncSession = Depends(get_db),
):
    ref = (await db.execute(select(Refund).where(Refund.id == refund_id))).scalar_one_or_none()
    if not ref:
        raise not_found("Refund not found")
    await approve_refund(db, ref, principal.user.id)
    await db.commit()
    return {"id": str(ref.id), "refund_no": ref.refund_no, "status": ref.status}


@router.get("/journal")
async def get_double_entry_journal(
    period_start: date | None = None,
    period_end: date | None = None,
    principal: Principal = Depends(require_permission("billing", "view")),
    db: AsyncSession = Depends(get_db),
):
    end = period_end or datetime.now(timezone.utc).date()
    start = period_start or (end - timedelta(days=30))
    batch = await build_balanced_journal_batch(
        db,
        branch_id=principal.effective_branch_id,
        period_start=start,
        period_end=end,
        created_by=principal.user.id,
    )
    await db.commit()
    return {
        "batch_no": batch.batch_no,
        "period_start": start.isoformat(),
        "period_end": end.isoformat(),
        "total_debit_usd": float(batch.total_debit_usd),
        "total_credit_usd": float(batch.total_credit_usd),
        "balanced": batch.total_debit_usd == batch.total_credit_usd,
        "lines": batch.lines_json,
    }
