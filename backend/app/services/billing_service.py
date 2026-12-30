"""Unified Dual-Currency Invoicing, KHQR/Cash Payments, Two-Person Refunds & Balanced Journal Exports (BR-BIL-01..04, BR-IAM-02)."""

from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import forbidden, unprocessable
from app.models.billing import (
    AccountingExportBatch,
    Invoice,
    InvoiceItem,
    KhqrTransaction,
    Payment,
    Refund,
)
from app.models.bookings import Booking, BookingStatusHistory
from app.models.catering import BookingCateringOrder
from app.models.equipment import BookingEquipment, EquipmentItem
from app.models.rooms import Room
from app.services.khqr_service import get_khqr_adapter, khqr_expiry_time
from app.services.numbering_service import get_default_tax_code, next_document_number, write_audit_log


def round_cash_khr(amount_khr: Decimal) -> tuple[Decimal, Decimal]:
    """Round physical cash KHR to nearest 100 KHR banknote and return (rounded, variance) (BR-BIL-02)."""
    rounded = (amount_khr / Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * Decimal("100")
    variance = (rounded - amount_khr).quantize(Decimal("1"))
    return rounded, variance


async def generate_unified_invoice(db: AsyncSession, booking: Booking) -> Invoice:
    """Create or refresh unified dual-currency invoice consolidating room, catering & equipment (BR-BIL-01)."""
    existing = (
        await db.execute(select(Invoice).where(Invoice.booking_id == booking.id))
    ).scalar_one_or_none()
    if existing and existing.status in ("paid", "cancelled"):
        return existing

    tax_code, tax_rate_pct = await get_default_tax_code(db)
    room = (await db.execute(select(Room).where(Room.id == booking.room_id))).scalar_one_or_none()
    catering_orders = (
        await db.execute(
            select(BookingCateringOrder).where(
                BookingCateringOrder.booking_id == booking.id,
                BookingCateringOrder.status != "cancelled",
            )
        )
    ).scalars().all()
    eq_rows = (
        await db.execute(
            select(BookingEquipment, EquipmentItem)
            .join(EquipmentItem, EquipmentItem.id == BookingEquipment.equipment_item_id)
            .where(BookingEquipment.booking_id == booking.id)
        )
    ).all()

    catering_sub = sum((Decimal(c.subtotal_usd) for c in catering_orders), Decimal("0.00"))
    equip_sub = sum((Decimal(e.fee_usd) for e, _ in eq_rows), Decimal("0.00"))
    room_sub = Decimal(booking.room_fee_usd)
    discount = Decimal(booking.discount_usd)
    subtotal = (room_sub + catering_sub + equip_sub).quantize(Decimal("0.01"))
    taxable = max(Decimal("0.00"), subtotal - discount)
    tax_usd = (taxable * tax_rate_pct / Decimal("100")).quantize(Decimal("0.01"))
    total_usd = (taxable + tax_usd).quantize(Decimal("0.01"))
    ex_rate = Decimal(booking.exchange_rate)
    total_khr = (total_usd * ex_rate).quantize(Decimal("1"), rounding=ROUND_HALF_UP)

    if existing:
        inv = existing
        # Clear previous items before rebuilding
        prev_items = (await db.execute(select(InvoiceItem).where(InvoiceItem.invoice_id == inv.id))).scalars().all()
        for pi in prev_items:
            await db.delete(pi)
    else:
        inv_no = await next_document_number(db, "INV")
        inv = Invoice(
            invoice_no=inv_no,
            branch_id=booking.branch_id,
            booking_id=booking.id,
            customer_id=booking.customer_id,
            tax_code=tax_code,
            exchange_rate=ex_rate,
            due_date=booking.start_time.date(),
        )
        db.add(inv)
        await db.flush()

    inv.subtotal_usd = subtotal
    inv.discount_usd = discount
    inv.tax_usd = tax_usd
    inv.total_usd = total_usd
    inv.total_khr = total_khr
    inv.balance_usd = max(Decimal("0.00"), (total_usd - Decimal(inv.paid_usd)).quantize(Decimal("0.01")))
    if inv.balance_usd <= Decimal("0.00") and total_usd > Decimal("0.00"):
        inv.status = "paid"
    elif Decimal(inv.paid_usd) > Decimal("0.00"):
        inv.status = "partially_paid"
    else:
        inv.status = "unpaid"

    # Line items
    db.add(
        InvoiceItem(
            invoice_id=inv.id,
            source_type="room",
            source_id=booking.room_id,
            description_en=f"Venue Rental: {room.name_en if room else 'Room'} ({booking.slot_type})",
            description_kh=f"ជួលបន្ទប់: {room.name_kh if room else ''}",
            qty=Decimal("1.0000"),
            unit_price_usd=room_sub,
            line_total_usd=room_sub,
        )
    )
    for co in catering_orders:
        db.add(
            InvoiceItem(
                invoice_id=inv.id,
                source_type="catering",
                source_id=co.id,
                description_en=f"Catering Order {co.order_no} ({co.order_source})",
                description_kh=f"បញ្ជាទិញអាហារសម្រន់ {co.order_no}",
                qty=Decimal("1.0000"),
                unit_price_usd=Decimal(co.subtotal_usd),
                line_total_usd=Decimal(co.subtotal_usd),
            )
        )
    for be, ei in eq_rows:
        db.add(
            InvoiceItem(
                invoice_id=inv.id,
                source_type="equipment",
                source_id=be.id,
                description_en=f"AV Add-on: {ei.name_en} ({be.qty} × {be.billable_hours}h)",
                description_kh=f"ឧបករណ៍បន្ថែម: {ei.name_kh}",
                qty=Decimal(be.qty),
                unit_price_usd=Decimal(be.hourly_fee_usd),
                line_total_usd=Decimal(be.fee_usd),
            )
        )

    await db.flush()
    return inv


async def record_payment(
    db: AsyncSession,
    *,
    invoice: Invoice,
    payment_method_code: str,
    currency_code: str,
    amount_tendered: Decimal,
    reference_no: str = "",
    received_by: uuid.UUID | None = None,
) -> Payment:
    if amount_tendered <= Decimal("0"):
        raise unprocessable("INVALID_AMOUNT", "Payment amount must be positive")
    ex_rate = Decimal(invoice.exchange_rate)
    rounding_khr = Decimal("0")
    if currency_code.upper() == "KHR":
        if payment_method_code == "cash_khr":
            rounded, variance = round_cash_khr(amount_tendered)
            rounding_khr = variance
            amount_usd = (rounded / ex_rate).quantize(Decimal("0.01"))
        else:
            amount_usd = (amount_tendered / ex_rate).quantize(Decimal("0.01"))
    else:
        amount_usd = amount_tendered.quantize(Decimal("0.01"))

    pay_no = await next_document_number(db, "PAY")
    payment = Payment(
        payment_no=pay_no,
        branch_id=invoice.branch_id,
        invoice_id=invoice.id,
        booking_id=invoice.booking_id,
        payment_method_code=payment_method_code,
        currency_code=currency_code.upper(),
        amount_tendered=amount_tendered,
        exchange_rate=ex_rate,
        amount_usd=amount_usd,
        rounding_khr=rounding_khr,
        reference_no=reference_no,
        status="posted",
        received_by=received_by,
    )
    db.add(payment)

    invoice.paid_usd = (Decimal(invoice.paid_usd) + amount_usd).quantize(Decimal("0.01"))
    invoice.balance_usd = max(Decimal("0.00"), (Decimal(invoice.total_usd) - invoice.paid_usd).quantize(Decimal("0.01")))
    if invoice.balance_usd <= Decimal("0.00"):
        invoice.status = "paid"
    else:
        invoice.status = "partially_paid"

    if invoice.booking_id:
        bkg = (await db.execute(select(Booking).where(Booking.id == invoice.booking_id))).scalar_one_or_none()
        if bkg:
            bkg.payment_status = "paid" if invoice.status == "paid" else "deposit_paid"
            if bkg.status == "pending":
                bkg.status = "confirmed"
                db.add(
                    BookingStatusHistory(
                        booking_id=bkg.id,
                        from_status="pending",
                        to_status="confirmed",
                        changed_by=received_by,
                        reason=f"Confirmed on payment {pay_no}",
                    )
                )

    await db.flush()
    return payment


async def create_khqr_charge(
    db: AsyncSession,
    *,
    invoice: Invoice,
    currency_code: str = "USD",
    amount_usd: Decimal | None = None,
) -> KhqrTransaction:
    amt_usd = (amount_usd if amount_usd is not None else Decimal(invoice.balance_usd or invoice.total_usd)).quantize(Decimal("0.01"))
    if amt_usd <= Decimal("0"):
        raise unprocessable("INVALID_AMOUNT", "KHQR amount must be greater than zero")

    if currency_code.upper() == "KHR":
        amt = (amt_usd * Decimal(invoice.exchange_rate)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    else:
        amt = amt_usd

    adapter = get_khqr_adapter()
    payload, md5_hash = adapter.generate_qr(amt, currency_code.upper(), invoice.invoice_no)
    tx = KhqrTransaction(
        branch_id=invoice.branch_id,
        invoice_id=invoice.id,
        booking_id=invoice.booking_id,
        mode="sandbox" if adapter.__class__.__name__.startswith("Sandbox") else "production",
        currency_code=currency_code.upper(),
        amount=amt,
        amount_usd=amt_usd,
        qr_payload=payload,
        md5_hash=md5_hash,
        status="pending",
        expires_at=khqr_expiry_time(15),
    )
    db.add(tx)
    await db.flush()
    return tx


async def settle_khqr_transaction(db: AsyncSession, tx: KhqrTransaction, actor_id: uuid.UUID | None = None) -> Payment:
    """Idempotently settle a KHQR transaction, post payment, and confirm booking (BR-BIL-03)."""
    if tx.status == "paid" and tx.payment_id:
        existing_pay = (await db.execute(select(Payment).where(Payment.id == tx.payment_id))).scalar_one()
        return existing_pay

    inv = (await db.execute(select(Invoice).where(Invoice.id == tx.invoice_id))).scalar_one()
    pay = await record_payment(
        db,
        invoice=inv,
        payment_method_code="bakong_khqr",
        currency_code=tx.currency_code,
        amount_tendered=Decimal(tx.amount),
        reference_no=tx.md5_hash[:16].upper(),
        received_by=actor_id,
    )
    tx.status = "paid"
    tx.payment_id = pay.id
    tx.settled_at = datetime.now(timezone.utc)
    await db.flush()
    return pay


async def approve_refund(db: AsyncSession, refund: Refund, approver_id: uuid.UUID) -> Refund:
    """Enforce Segregation of Duties: creator cannot approve own refund (BR-IAM-02, SEC-07)."""
    if refund.created_by == approver_id:
        raise forbidden("SELF_APPROVAL_FORBIDDEN", "Refund creator cannot approve their own refund request")
    if refund.status != "draft":
        raise unprocessable("INVALID_STATE", f"Refund is already {refund.status}")
    refund.status = "approved"
    refund.approved_by = approver_id
    refund.approved_at = datetime.now(timezone.utc)
    await write_audit_log(
        db,
        action="refund.approve",
        entity_type="refund",
        entity_id=str(refund.id),
        branch_id=refund.branch_id,
        actor_id=approver_id,
        after_json={"refund_no": refund.refund_no, "amount_usd": str(refund.amount_usd), "status": "approved"},
    )
    await db.flush()
    return refund


async def build_balanced_journal_batch(
    db: AsyncSession,
    *,
    branch_id: uuid.UUID | None,
    period_start: date,
    period_end: date,
    created_by: uuid.UUID | None,
) -> AccountingExportBatch:
    """Generate double-entry accounting journal where total_debit_usd == total_credit_usd (FR-069)."""
    pay_q = select(Payment).where(Payment.status == "posted")
    inv_q = select(Invoice).where(Invoice.status != "cancelled")
    if branch_id:
        pay_q = pay_q.where(Payment.branch_id == branch_id)
        inv_q = inv_q.where(Invoice.branch_id == branch_id)

    payments = (await db.execute(pay_q)).scalars().all()
    invoices = (await db.execute(inv_q)).scalars().all()

    filtered_payments = [p for p in payments if period_start <= p.paid_at.date() <= period_end]
    filtered_invoices = [i for i in invoices if period_start <= i.issued_at.date() <= period_end]

    lines: list[dict] = []
    total_debit = Decimal("0.00")
    total_credit = Decimal("0.00")

    # Revenue recognition from invoices
    rev_net = sum((Decimal(i.subtotal_usd) - Decimal(i.discount_usd) for i in filtered_invoices), Decimal("0.00")).quantize(Decimal("0.01"))
    vat_out = sum((Decimal(i.tax_usd) for i in filtered_invoices), Decimal("0.00")).quantize(Decimal("0.01"))
    ar_gross = (rev_net + vat_out).quantize(Decimal("0.01"))

    if ar_gross > Decimal("0.00"):
        lines.append({"account": "1200", "name": "Accounts Receivable — Venue Guests", "debit_usd": str(ar_gross), "credit_usd": "0.00"})
        lines.append({"account": "4100", "name": "Venue, Catering & AV Revenue", "debit_usd": "0.00", "credit_usd": str(rev_net)})
        if vat_out > Decimal("0.00"):
            lines.append({"account": "2210", "name": "Output VAT Payable (Cambodia)", "debit_usd": "0.00", "credit_usd": str(vat_out)})
        total_debit += ar_gross
        total_credit += rev_net + vat_out

    # Cash / Bakong KHQR collections
    cash_total = sum((Decimal(p.amount_usd) for p in filtered_payments), Decimal("0.00")).quantize(Decimal("0.01"))
    if cash_total > Decimal("0.00"):
        lines.append({"account": "1010", "name": "Cash & Bakong KHQR Settlement", "debit_usd": str(cash_total), "credit_usd": "0.00"})
        lines.append({"account": "1200", "name": "Accounts Receivable — Venue Guests", "debit_usd": "0.00", "credit_usd": str(cash_total)})
        total_debit += cash_total
        total_credit += cash_total

    batch_no = await next_document_number(db, "EXP")
    batch = AccountingExportBatch(
        batch_no=batch_no,
        branch_id=branch_id,
        period_start=period_start,
        period_end=period_end,
        total_debit_usd=total_debit,
        total_credit_usd=total_credit,
        status="exported",
        lines_json=lines,
        created_by=created_by,
    )
    db.add(batch)
    await db.flush()
    return batch
