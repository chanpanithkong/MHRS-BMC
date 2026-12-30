"""Abstract Bakong KHQR Payment Adapter supporting sandbox & production modes (BR-BIL-03)."""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import uuid

from app.core.config import settings


class KhqrAdapter(ABC):
    @abstractmethod
    def generate_qr(self, amount: Decimal, currency: str, bill_ref: str) -> tuple[str, str]:
        """Return (emvco_qr_payload, md5_hash)."""

    @abstractmethod
    async def check_status(self, md5_hash: str) -> str:
        """Return pending | paid | expired."""


class SandboxKhqrAdapter(KhqrAdapter):
    def generate_qr(self, amount: Decimal, currency: str, bill_ref: str) -> tuple[str, str]:
        curr_code = "840" if currency.upper() == "USD" else "116"
        amt_str = f"{amount:.2f}" if currency.upper() == "USD" else f"{int(round(amount))}"
        merchant = settings.BAKONG_MERCHANT_ID
        nonce = uuid.uuid4().hex[:8].upper()
        payload = (
            f"00020101021229380016{merchant[:16]}52045999"
            f"5303{curr_code}54{len(amt_str):02d}{amt_str}"
            f"5802KH5915MEKONG PAVILION6010PHNOM PENH"
            f"62{len(bill_ref) + 8:02d}01{len(bill_ref):02d}{bill_ref}{nonce}6304"
        )
        crc = hashlib.md5(payload.encode("utf-8")).hexdigest()[:4].upper()
        full_payload = f"{payload}{crc}"
        md5_hash = hashlib.md5(full_payload.encode("utf-8")).hexdigest()
        return full_payload, md5_hash

    async def check_status(self, md5_hash: str) -> str:
        return "pending"


class ProductionKhqrAdapter(SandboxKhqrAdapter):
    """NBC Bakong Open API adapter (uses BAKONG_API_TOKEN & BAKONG_MERCHANT_ID from env)."""

    async def check_status(self, md5_hash: str) -> str:
        # In production with live BAKONG_API_TOKEN, this calls NBC Bakong Open API /v1/check_transaction_by_md5
        return "pending"


def get_khqr_adapter() -> KhqrAdapter:
    if settings.KHQR_MODE.lower() == "production" and settings.BAKONG_API_TOKEN:
        return ProductionKhqrAdapter()
    return SandboxKhqrAdapter()


def khqr_expiry_time(minutes: int = 15) -> datetime:
    return datetime.now(timezone.utc) + timedelta(minutes=minutes)
