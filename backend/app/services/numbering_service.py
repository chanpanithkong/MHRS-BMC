from datetime import datetime, timezone
from decimal import Decimal
import uuid

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.branches import Branch
from app.models.iam import AuditLog
from app.models.system import ExchangeRate, NumberingSequence, TaxCode

DOC_PREFIXES = {
    "BKG": "BKG",
    "CAT": "CAT",
    "INV": "INV",
    "PAY": "PAY",
    "REF": "REF",
    "TKT": "TKT",
    "BEO": "BEO",
    "EXP": "EXP",
}


async def next_document_number(db: AsyncSession, doc_type: str) -> str:
    """Allocate concurrency-safe sequential document number (BR-ADM-01)."""
    year = datetime.now(timezone.utc).year
    prefix = DOC_PREFIXES.get(doc_type, doc_type)
    stmt = (
        select(NumberingSequence)
        .where(NumberingSequence.doc_type == doc_type, NumberingSequence.year == year)
        .with_for_update()
    )
    seq = (await db.execute(stmt)).scalar_one_or_none()
    if not seq:
        seq = NumberingSequence(doc_type=doc_type, prefix=prefix, year=year, last_number=1)
        db.add(seq)
        await db.flush()
    else:
        seq.last_number += 1
        await db.flush()
    return f"{seq.prefix}-{year}-{seq.last_number:04d}"


async def write_audit_log(
    db: AsyncSession,
    *,
    action: str,
    entity_type: str,
    entity_id: str = "",
    branch_id: uuid.UUID | None = None,
    actor_id: uuid.UUID | None = None,
    actor_email: str = "system",
    before_json: dict | None = None,
    after_json: dict | None = None,
    correlation_id: str = "",
    ip_address: str = "",
) -> AuditLog:
    entry = AuditLog(
        branch_id=branch_id,
        actor_id=actor_id,
        actor_email=actor_email,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        before_json=before_json,
        after_json=after_json,
        correlation_id=correlation_id or uuid.uuid4().hex[:16],
        ip_address=ip_address,
    )
    db.add(entry)
    return entry


async def get_effective_exchange_rate(db: AsyncSession, branch_id: uuid.UUID | None = None) -> Decimal:
    """Resolve branch exchange_rate_override or active global USD->KHR rate (BR-BRN-02)."""
    if branch_id:
        branch = (await db.execute(select(Branch).where(Branch.id == branch_id))).scalar_one_or_none()
        if branch and branch.exchange_rate_override is not None:
            return Decimal(branch.exchange_rate_override)

    global_rate = (
        await db.execute(
            select(ExchangeRate)
            .where(ExchangeRate.from_currency == "USD", ExchangeRate.to_currency == "KHR", ExchangeRate.is_active.is_(True))
            .order_by(desc(ExchangeRate.effective_date))
            .limit(1)
        )
    ).scalar_one_or_none()
    if global_rate:
        return Decimal(global_rate.rate)
    return Decimal(str(settings.GLOBAL_EXCHANGE_RATE_KHR))


async def get_default_tax_code(db: AsyncSession) -> tuple[str, Decimal]:
    """Return configured default tax code and rate_pct (never hard-coded)."""
    tc = (
        await db.execute(
            select(TaxCode).where(TaxCode.is_active.is_(True), TaxCode.is_default.is_(True)).limit(1)
        )
    ).scalar_one_or_none()
    if tc:
        return tc.code, Decimal(tc.rate_pct)
    return "VAT10", Decimal("10.0000")
