from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
from typing import Any
from urllib.parse import parse_qsl

from jose import JWTError, jwt
from passlib.context import CryptContext
import pyotp

from app.core.config import settings

pwd_context = CryptContext(
    schemes=["argon2", "bcrypt"],
    deprecated="auto",
)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return pwd_context.verify(plain_password, password_hash)
    except Exception:
        return False


def generate_secure_token(nbytes: int = 32) -> str:
    """Generate >= 256-bit cryptographically random URL-safe token (SEC-12)."""
    return secrets.token_urlsafe(nbytes)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_access_token(
    subject: str,
    role: str,
    branch_id: str | None,
    session_id: str,
    active_branch_id: str | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "branch_id": branch_id,
        "active_branch_id": active_branch_id if active_branch_id is not None else branch_id,
        "sid": session_id,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(subject: str, family_id: str, session_id: str) -> tuple[str, datetime]:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload: dict[str, Any] = {
        "sub": subject,
        "fam": family_id,
        "sid": session_id,
        "jti": secrets.token_hex(16),
        "type": "refresh",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM), expire


def decode_token(token: str) -> dict[str, Any] | None:
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return None


def generate_totp_secret() -> str:
    return pyotp.random_base32()


def get_totp_uri(secret: str, email: str) -> str:
    return pyotp.totp.TOTP(secret).provisioning_uri(name=email, issuer_name="Mekong Pavilion EMRS")


def verify_totp_code(secret: str, code: str) -> bool:
    if not secret or not code:
        return False
    return pyotp.TOTP(secret).verify(code.strip(), valid_window=1)


def verify_telegram_webhook_secret(header_secret: str | None) -> bool:
    """Constant-time verification of X-Telegram-Bot-Api-Secret-Token (BR-TLG-01, SEC-08)."""
    if not header_secret:
        return False
    return hmac.compare_digest(header_secret, settings.TELEGRAM_WEBHOOK_SECRET)


def verify_telegram_miniapp_init_data(init_data: str, bot_token: str | None = None, max_age_seconds: int = 300) -> dict[str, Any] | None:
    """Verify Telegram WebApp initData HMAC-SHA256 & auth_date freshness (BR-TLG-02, SEC-10)."""
    token = bot_token or settings.TELEGRAM_BOT_TOKEN
    if not init_data or not token:
        return None
    parsed = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed.pop("hash", None)
    if not received_hash:
        return None
    auth_date_str = parsed.get("auth_date")
    if not auth_date_str or not auth_date_str.isdigit():
        return None
    now_ts = int(datetime.now(timezone.utc).timestamp())
    if abs(now_ts - int(auth_date_str)) > max_age_seconds:
        return None

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
    secret_key = hmac.new(b"WebAppData", token.encode("utf-8"), hashlib.sha256).digest()
    computed_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(computed_hash, received_hash):
        return None
    return parsed
