from datetime import datetime, timedelta, timezone
import uuid

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, EmailStr
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import Principal, get_current_principal
from app.core.exceptions import AppError, bad_request, forbidden, not_found, unauthorized
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_totp_secret,
    get_totp_uri,
    hash_password,
    hash_token,
    verify_password,
    verify_totp_code,
)
from app.models.branches import Branch
from app.models.iam import AuditLog, RefreshToken, User, UserSession
from app.services.numbering_service import write_audit_log

router = APIRouter(prefix="/auth", tags=["Authentication & Sessions"])


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    totp_code: str | None = None


class RefreshRequest(BaseModel):
    refresh_token: str


class SwitchBranchRequest(BaseModel):
    branch_id: str | None = None  # None or "ALL" for All Branches


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class TotpVerifyRequest(BaseModel):
    code: str


def _serialize_user(user: User, active_branch_id: uuid.UUID | None, permissions: dict) -> dict:
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
        "role_code": user.role_code,
        "branch_id": str(user.branch_id) if user.branch_id else None,
        "active_branch_id": str(active_branch_id) if active_branch_id else None,
        "mfa_enabled": user.mfa_enabled,
        "preferred_locale": user.preferred_locale,
        "permissions": permissions,
    }


@router.post("/login")
async def login(body: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    ip = request.client.host if request.client else ""
    ua = request.headers.get("user-agent", "")[:240]
    user = (
        await db.execute(select(User).where(User.email == body.email.lower().strip()))
    ).scalar_one_or_none()

    now = datetime.now(timezone.utc)
    if not user or not user.is_active:
        raise unauthorized("INVALID_CREDENTIALS", "Invalid email or password")

    if user.locked_until:
        locked = user.locked_until if user.locked_until.tzinfo else user.locked_until.replace(tzinfo=timezone.utc)
        if locked > now:
            raise AppError(423, "ACCOUNT_LOCKED", "Account is temporarily locked due to failed login attempts")

    if not verify_password(body.password, user.password_hash):
        user.failed_login_count += 1
        if user.failed_login_count >= 5:
            user.locked_until = now + timedelta(minutes=15)
        await write_audit_log(
            db,
            action="auth.login_failed",
            entity_type="user",
            entity_id=str(user.id),
            branch_id=user.branch_id,
            actor_id=user.id,
            actor_email=user.email,
            after_json={"failed_login_count": user.failed_login_count},
            ip_address=ip,
        )
        await db.commit()
        if user.failed_login_count >= 5:
            raise AppError(423, "ACCOUNT_LOCKED", "Account locked for 15 minutes after 5 failed attempts")
        raise unauthorized("INVALID_CREDENTIALS", "Invalid email or password")

    if user.mfa_enabled:
        if not body.totp_code:
            return {"mfa_required": True, "message": "Enter 6-digit authenticator code"}
        if not verify_totp_code(user.mfa_secret or "", body.totp_code):
            raise unauthorized("INVALID_TOTP", "Invalid authenticator verification code")

    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = now

    family_id = uuid.uuid4().hex
    session = UserSession(
        user_id=user.id,
        family_id=family_id,
        active_branch_id=user.branch_id,
        ip_address=ip,
        user_agent=ua,
    )
    db.add(session)
    await db.flush()

    access_token = create_access_token(
        subject=str(user.id),
        role=user.role_code,
        branch_id=str(user.branch_id) if user.branch_id else None,
        session_id=str(session.id),
        active_branch_id=str(user.branch_id) if user.branch_id else None,
    )
    refresh_token, exp = create_refresh_token(str(user.id), family_id, str(session.id))
    db.add(
        RefreshToken(
            session_id=session.id,
            user_id=user.id,
            family_id=family_id,
            token_hash=hash_token(refresh_token),
            expires_at=exp,
        )
    )
    await write_audit_log(
        db,
        action="auth.login_success",
        entity_type="user",
        entity_id=str(user.id),
        branch_id=user.branch_id,
        actor_id=user.id,
        actor_email=user.email,
        ip_address=ip,
    )
    await db.commit()

    from app.core.deps import _load_role_permissions

    perms = await _load_role_permissions(db, user.role_code)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": _serialize_user(user, user.branch_id, perms),
    }


@router.post("/refresh")
async def refresh_tokens(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    payload = decode_token(body.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise unauthorized("INVALID_REFRESH", "Invalid or expired refresh token")

    thash = hash_token(body.refresh_token)
    rt = (await db.execute(select(RefreshToken).where(RefreshToken.token_hash == thash))).scalar_one_or_none()
    if not rt:
        raise unauthorized("INVALID_REFRESH", "Refresh token not recognized")

    now = datetime.now(timezone.utc)
    # Replay detection: revoke entire token family & session (BR-IAM-01, SEC-02)
    if rt.used_at is not None or rt.revoked_at is not None:
        fam_tokens = (await db.execute(select(RefreshToken).where(RefreshToken.family_id == rt.family_id))).scalars().all()
        for t in fam_tokens:
            t.revoked_at = now
        sess = (await db.execute(select(UserSession).where(UserSession.id == rt.session_id))).scalar_one_or_none()
        if sess:
            sess.revoked_at = now
        await db.commit()
        raise unauthorized("TOKEN_REUSE_DETECTED", "Refresh token replay detected; session family revoked")

    sess = (
        await db.execute(
            select(UserSession).where(UserSession.id == rt.session_id, UserSession.revoked_at.is_(None))
        )
    ).scalar_one_or_none()
    if not sess:
        raise unauthorized("SESSION_REVOKED", "Session revoked")

    user = (await db.execute(select(User).where(User.id == rt.user_id, User.is_active.is_(True)))).scalar_one_or_none()
    if not user:
        raise unauthorized("UNAUTHORIZED", "User inactive")

    rt.used_at = now
    new_access = create_access_token(
        subject=str(user.id),
        role=user.role_code,
        branch_id=str(user.branch_id) if user.branch_id else None,
        session_id=str(sess.id),
        active_branch_id=str(sess.active_branch_id) if sess.active_branch_id else None,
    )
    new_refresh, exp = create_refresh_token(str(user.id), rt.family_id, str(sess.id))
    db.add(
        RefreshToken(
            session_id=sess.id,
            user_id=user.id,
            family_id=rt.family_id,
            token_hash=hash_token(new_refresh),
            expires_at=exp,
        )
    )
    await db.commit()
    return {"access_token": new_access, "refresh_token": new_refresh, "token_type": "bearer"}


@router.post("/logout")
async def logout(principal: Principal = Depends(get_current_principal), db: AsyncSession = Depends(get_db)):
    now = datetime.now(timezone.utc)
    sess = (await db.execute(select(UserSession).where(UserSession.id == principal.session_id))).scalar_one_or_none()
    if sess:
        sess.revoked_at = now
        tokens = (await db.execute(select(RefreshToken).where(RefreshToken.session_id == sess.id))).scalars().all()
        for t in tokens:
            t.revoked_at = now
    await db.commit()
    return {"status": "logged_out"}


@router.get("/me")
async def get_me(principal: Principal = Depends(get_current_principal)):
    return _serialize_user(principal.user, principal.effective_branch_id, principal.permissions)


@router.post("/switch-branch")
async def switch_branch(
    body: SwitchBranchRequest,
    principal: Principal = Depends(get_current_principal),
    db: AsyncSession = Depends(get_db),
):
    if not principal.is_hq_admin:
        raise forbidden("FORBIDDEN", "Only HQ Admin can switch between branches")

    target_id: uuid.UUID | None = None
    if body.branch_id and body.branch_id.upper() != "ALL":
        try:
            target_id = uuid.UUID(body.branch_id)
        except ValueError:
            raise bad_request("INVALID_BRANCH", "Invalid branch UUID")
        br = (await db.execute(select(Branch).where(Branch.id == target_id, Branch.is_active.is_(True)))).scalar_one_or_none()
        if not br:
            raise not_found("Branch not found")

    sess = (await db.execute(select(UserSession).where(UserSession.id == principal.session_id))).scalar_one_or_none()
    if sess:
        sess.active_branch_id = target_id
    await db.commit()

    new_access = create_access_token(
        subject=str(principal.user.id),
        role=principal.role_code,
        branch_id=None,
        session_id=str(principal.session_id),
        active_branch_id=str(target_id) if target_id else None,
    )
    return {
        "access_token": new_access,
        "active_branch_id": str(target_id) if target_id else None,
    }


@router.post("/change-password")
async def change_password(
    body: ChangePasswordRequest,
    principal: Principal = Depends(get_current_principal),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(body.current_password, principal.user.password_hash):
        raise bad_request("INVALID_PASSWORD", "Current password is incorrect")
    if len(body.new_password) < 8:
        raise bad_request("WEAK_PASSWORD", "New password must be at least 8 characters")
    principal.user.password_hash = hash_password(body.new_password)
    await write_audit_log(
        db,
        action="auth.password_changed",
        entity_type="user",
        entity_id=str(principal.user.id),
        branch_id=principal.user.branch_id,
        actor_id=principal.user.id,
        actor_email=principal.user.email,
    )
    await db.commit()
    return {"status": "password_updated"}


@router.post("/mfa/setup")
async def setup_mfa(principal: Principal = Depends(get_current_principal), db: AsyncSession = Depends(get_db)):
    secret = generate_totp_secret()
    principal.user.mfa_secret = secret
    await db.commit()
    return {
        "secret": secret,
        "otpauth_uri": get_totp_uri(secret, principal.user.email),
    }


@router.post("/mfa/enable")
async def enable_mfa(
    body: TotpVerifyRequest,
    principal: Principal = Depends(get_current_principal),
    db: AsyncSession = Depends(get_db),
):
    if not principal.user.mfa_secret or not verify_totp_code(principal.user.mfa_secret, body.code):
        raise bad_request("INVALID_TOTP", "Invalid authenticator code")
    principal.user.mfa_enabled = True
    await write_audit_log(
        db,
        action="auth.mfa_enabled",
        entity_type="user",
        entity_id=str(principal.user.id),
        actor_id=principal.user.id,
        actor_email=principal.user.email,
    )
    await db.commit()
    return {"mfa_enabled": True}


@router.post("/mfa/disable")
async def disable_mfa(
    body: TotpVerifyRequest,
    principal: Principal = Depends(get_current_principal),
    db: AsyncSession = Depends(get_db),
):
    if principal.user.mfa_enabled and not verify_totp_code(principal.user.mfa_secret or "", body.code):
        raise bad_request("INVALID_TOTP", "Invalid authenticator code")
    principal.user.mfa_enabled = False
    principal.user.mfa_secret = None
    await db.commit()
    return {"mfa_enabled": False}


@router.get("/sessions")
async def list_my_sessions(principal: Principal = Depends(get_current_principal), db: AsyncSession = Depends(get_db)):
    sessions = (
        await db.execute(
            select(UserSession)
            .where(UserSession.user_id == principal.user.id)
            .order_by(desc(UserSession.created_at))
            .limit(20)
        )
    ).scalars().all()
    logs = (
        await db.execute(
            select(AuditLog)
            .where(AuditLog.actor_id == principal.user.id, AuditLog.action.like("auth.%"))
            .order_by(desc(AuditLog.created_at))
            .limit(20)
        )
    ).scalars().all()
    return {
        "sessions": [
            {
                "id": str(s.id),
                "ip_address": s.ip_address,
                "user_agent": s.user_agent,
                "created_at": s.created_at.isoformat(),
                "revoked_at": s.revoked_at.isoformat() if s.revoked_at else None,
                "is_current": s.id == principal.session_id,
            }
            for s in sessions
        ],
        "login_history": [
            {
                "id": str(l.id),
                "action": l.action,
                "ip_address": l.ip_address,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ],
    }


@router.delete("/sessions/{session_id}")
async def revoke_session(
    session_id: uuid.UUID,
    principal: Principal = Depends(get_current_principal),
    db: AsyncSession = Depends(get_db),
):
    sess = (
        await db.execute(
            select(UserSession).where(UserSession.id == session_id, UserSession.user_id == principal.user.id)
        )
    ).scalar_one_or_none()
    if not sess:
        raise not_found("Session not found")
    sess.revoked_at = datetime.now(timezone.utc)
    await db.commit()
    return {"status": "revoked"}
