"""Branches, Rooms & Split Halls, Customers, IAM/RBAC Matrix, Reports, Telegram, Attachments & System Health."""

from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, File, Header, Query, Request, Response, UploadFile
from pydantic import BaseModel, EmailStr
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import Principal, get_current_principal, require_permission
from app.core.exceptions import bad_request, forbidden, not_found, unauthorized, unprocessable
from app.core.rbac import ACTIONS, DEFAULT_RBAC_MATRIX, MODULES, ROLE_DEFINITIONS
from app.core.security import (
    generate_secure_token,
    hash_password,
    verify_telegram_miniapp_init_data,
    verify_telegram_webhook_secret,
)
from app.models.bookings import Booking
from app.models.branches import Branch, BranchHoliday, BranchWifiRotation
from app.models.catering import BookingCateringOrder, CateringItem
from app.models.customers import Customer
from app.models.equipment import EquipmentItem
from app.models.iam import AuditLog, Permission, Role, RolePermission, User
from app.models.rooms import Room, RoomLayout, RoomStatusLog
from app.models.support import SupportTicket
from app.models.system import (
    ArqJobRun,
    Attachment,
    ExchangeRate,
    NumberingSequence,
    ReportRun,
    SystemSetting,
    TaxCode,
    TelegramWebhookEvent,
)
from app.services.it_support_service import update_ticket_status
from app.services.numbering_service import write_audit_log
from app.services.report_service import REPORT_CATALOG, export_report_pdf, export_report_xlsx, run_report_data
from app.services.storage_service import generate_presigned_url, load_attachment_bytes, store_attachment_bytes

router = APIRouter(tags=["Branches, Rooms, Customers, IAM, Reports & System"])


# ── M02 BRANCHES ────────────────────────────────────────────────────────────────
class BranchCreate(BaseModel):
    code: str
    name_en: str
    name_kh: str
    address_en: str = ""
    address_kh: str = ""
    phone: str = ""
    email: str = ""
    exchange_rate_override: Decimal | None = None
    wifi_ssid: str = "MekongPavilion-Guest"
    wifi_password: str = "Mekong2026!"


class WifiRotateRequest(BaseModel):
    new_ssid: str
    new_password: str
    reason: str = "Scheduled security rotation"


@router.get("/branches")
async def list_branches(
    principal: Principal = Depends(require_permission("branches", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(Branch).order_by(Branch.code)
    if not principal.is_hq_admin and principal.user.branch_id:
        q = q.where(Branch.id == principal.user.branch_id)
    rows = (await db.execute(q)).scalars().all()
    return {
        "items": [
            {
                "id": str(b.id),
                "code": b.code,
                "name_en": b.name_en,
                "name_kh": b.name_kh,
                "address_en": b.address_en,
                "address_kh": b.address_kh,
                "phone": b.phone,
                "email": b.email,
                "exchange_rate_override": float(b.exchange_rate_override) if b.exchange_rate_override else None,
                "wifi_ssid": b.wifi_ssid,
                "open_time": b.open_time.strftime("%H:%M"),
                "close_time": b.close_time.strftime("%H:%M"),
                "is_active": b.is_active,
            }
            for b in rows
        ]
    }


@router.post("/branches")
async def create_branch(
    body: BranchCreate,
    principal: Principal = Depends(require_permission("branches", "create")),
    db: AsyncSession = Depends(get_db),
):
    br = Branch(
        code=body.code.upper().strip(),
        name_en=body.name_en,
        name_kh=body.name_kh,
        address_en=body.address_en,
        address_kh=body.address_kh,
        phone=body.phone,
        email=body.email,
        exchange_rate_override=body.exchange_rate_override,
        wifi_ssid=body.wifi_ssid,
        wifi_password=body.wifi_password,
    )
    db.add(br)
    await db.commit()
    return {"id": str(br.id), "code": br.code}


@router.post("/branches/{branch_id}/rotate-wifi")
async def rotate_branch_wifi(
    branch_id: uuid.UUID,
    body: WifiRotateRequest,
    principal: Principal = Depends(require_permission("branches", "update")),
    db: AsyncSession = Depends(get_db),
):
    br = (await db.execute(select(Branch).where(Branch.id == branch_id))).scalar_one_or_none()
    if not br:
        raise not_found("Branch not found")
    prev_ssid = br.wifi_ssid
    br.wifi_ssid = body.new_ssid
    br.wifi_password = body.new_password
    db.add(
        BranchWifiRotation(
            branch_id=br.id,
            previous_ssid=prev_ssid,
            new_ssid=body.new_ssid,
            rotated_by=principal.user.id,
            reason=body.reason,
        )
    )
    await db.commit()
    return {"status": "rotated", "wifi_ssid": br.wifi_ssid}


# ── M03 ROOMS & SPLIT HALLS ─────────────────────────────────────────────────────
class RoomCreate(BaseModel):
    branch_id: uuid.UUID | None = None
    parent_room_id: uuid.UUID | None = None
    code: str
    name_en: str
    name_kh: str
    floor: str = "1F"
    room_type: str = "meeting_room"
    capacity: int = 12
    hourly_rate_usd: Decimal = Decimal("40.00")
    half_day_rate_usd: Decimal = Decimal("140.00")
    full_day_rate_usd: Decimal = Decimal("260.00")
    setup_buffer_mins: int = 15
    teardown_buffer_mins: int = 15
    ghost_release_eligible: bool = True
    amenities_json: list[str] = []


@router.get("/rooms")
async def list_rooms(
    principal: Principal = Depends(require_permission("rooms", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(Room).order_by(Room.code)
    if principal.effective_branch_id:
        q = q.where(Room.branch_id == principal.effective_branch_id)
    rooms = (await db.execute(q)).scalars().all()
    branches = {b.id: b for b in (await db.execute(select(Branch))).scalars().all()}
    return {
        "items": [
            {
                "id": str(r.id),
                "branch_id": str(r.branch_id),
                "branch_code": branches[r.branch_id].code if r.branch_id in branches else "",
                "parent_room_id": str(r.parent_room_id) if r.parent_room_id else None,
                "code": r.code,
                "name_en": r.name_en,
                "name_kh": r.name_kh,
                "floor": r.floor,
                "room_type": r.room_type,
                "capacity": r.capacity,
                "hourly_rate_usd": float(r.hourly_rate_usd),
                "half_day_rate_usd": float(r.half_day_rate_usd),
                "full_day_rate_usd": float(r.full_day_rate_usd),
                "setup_buffer_mins": r.setup_buffer_mins,
                "teardown_buffer_mins": r.teardown_buffer_mins,
                "ghost_release_eligible": r.ghost_release_eligible,
                "status": r.status,
                "qr_token": r.qr_token,
                "amenities_json": r.amenities_json,
                "is_active": r.is_active,
            }
            for r in rooms
        ]
    }


@router.post("/rooms")
async def create_room(
    body: RoomCreate,
    principal: Principal = Depends(require_permission("rooms", "create")),
    db: AsyncSession = Depends(get_db),
):
    bid = principal.effective_branch_id or body.branch_id or (await db.execute(select(Branch.id).limit(1))).scalar_one()
    if body.parent_room_id:
        parent = (await db.execute(select(Room).where(Room.id == body.parent_room_id))).scalar_one_or_none()
        if not parent:
            raise not_found("Parent hall not found")
        if parent.parent_room_id is not None:
            raise unprocessable("SPLIT_DEPTH_EXCEEDED", "Split-hall hierarchy depth is strictly limited to 1 level")

    rm = Room(
        branch_id=bid,
        parent_room_id=body.parent_room_id,
        code=body.code.upper().strip(),
        name_en=body.name_en,
        name_kh=body.name_kh,
        floor=body.floor,
        room_type=body.room_type,
        capacity=body.capacity,
        hourly_rate_usd=body.hourly_rate_usd,
        half_day_rate_usd=body.half_day_rate_usd,
        full_day_rate_usd=body.full_day_rate_usd,
        setup_buffer_mins=body.setup_buffer_mins,
        teardown_buffer_mins=body.teardown_buffer_mins,
        ghost_release_eligible=body.ghost_release_eligible,
        qr_token=generate_secure_token(24),
        amenities_json=body.amenities_json,
    )
    db.add(rm)
    await db.commit()
    return {"id": str(rm.id), "code": rm.code, "qr_token": rm.qr_token}


@router.post("/rooms/{room_id}/status")
async def update_room_status(
    room_id: uuid.UUID,
    status: str = Query(..., pattern="^(available|occupied|cleaning|maintenance)$"),
    reason: str = "",
    principal: Principal = Depends(require_permission("rooms", "update")),
    db: AsyncSession = Depends(get_db),
):
    rm = (await db.execute(select(Room).where(Room.id == room_id))).scalar_one_or_none()
    if not rm:
        raise not_found("Room not found")
    prev = rm.status
    rm.status = status
    db.add(RoomStatusLog(room_id=rm.id, previous_status=prev, new_status=status, changed_by=principal.user.id, reason=reason))
    await db.commit()
    return {"id": str(rm.id), "status": rm.status}


@router.post("/rooms/{room_id}/rotate-qr")
async def rotate_room_qr(
    room_id: uuid.UUID,
    principal: Principal = Depends(require_permission("rooms", "update")),
    db: AsyncSession = Depends(get_db),
):
    rm = (await db.execute(select(Room).where(Room.id == room_id))).scalar_one_or_none()
    if not rm:
        raise not_found("Room not found")
    rm.qr_token = generate_secure_token(24)
    await db.commit()
    return {"id": str(rm.id), "qr_token": rm.qr_token}


# ── M04 CUSTOMERS ───────────────────────────────────────────────────────────────
class CustomerCreate(BaseModel):
    full_name: str
    company_name: str = ""
    phone: str
    email: str = ""
    tax_id: str = ""
    discount_pct: Decimal = Decimal("0.00")
    is_vip: bool = False


@router.get("/customers")
async def list_customers(
    principal: Principal = Depends(require_permission("customers", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(Customer).order_by(desc(Customer.created_at)).limit(200)
    if principal.effective_branch_id:
        q = q.where((Customer.branch_id == principal.effective_branch_id) | (Customer.branch_id.is_(None)))
    rows = (await db.execute(q)).scalars().all()
    return {
        "items": [
            {
                "id": str(c.id),
                "full_name": c.full_name,
                "company_name": c.company_name,
                "phone": c.phone,
                "email": c.email,
                "tax_id": c.tax_id,
                "discount_pct": float(c.discount_pct),
                "is_vip": c.is_vip,
                "telegram_username": c.telegram_username,
                "is_active": c.is_active,
            }
            for c in rows
        ]
    }


@router.post("/customers")
async def create_customer(
    body: CustomerCreate,
    principal: Principal = Depends(require_permission("customers", "create")),
    db: AsyncSession = Depends(get_db),
):
    c = Customer(
        branch_id=principal.effective_branch_id,
        full_name=body.full_name.strip(),
        company_name=body.company_name.strip(),
        phone=body.phone.strip(),
        email=body.email.strip(),
        tax_id=body.tax_id.strip(),
        discount_pct=min(Decimal("50.00"), max(Decimal("0.00"), body.discount_pct)),
        is_vip=body.is_vip,
    )
    db.add(c)
    await db.commit()
    return {"id": str(c.id), "full_name": c.full_name}


# ── M13 IAM, USERS, 3-VIEW RBAC MATRIX & AUDIT ──────────────────────────────────
class StaffUserCreate(BaseModel):
    email: EmailStr
    full_name: str
    phone: str = ""
    password: str
    role_code: str
    branch_id: uuid.UUID | None = None
    telegram_user_id: str | None = None


class RbacMatrixUpdate(BaseModel):
    role_code: str
    permissions: dict[str, dict[str, bool]]


@router.get("/iam/users")
async def list_staff_users(
    principal: Principal = Depends(require_permission("iam", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(User).order_by(User.full_name)
    if principal.effective_branch_id:
        q = q.where(User.branch_id == principal.effective_branch_id)
    users = (await db.execute(q)).scalars().all()
    branches = {b.id: b for b in (await db.execute(select(Branch))).scalars().all()}
    return {
        "items": [
            {
                "id": str(u.id),
                "email": u.email,
                "full_name": u.full_name,
                "phone": u.phone,
                "role_code": u.role_code,
                "branch_id": str(u.branch_id) if u.branch_id else None,
                "branch_code": branches[u.branch_id].code if u.branch_id and u.branch_id in branches else "ALL",
                "mfa_enabled": u.mfa_enabled,
                "is_active": u.is_active,
                "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            }
            for u in users
        ]
    }


@router.post("/iam/users")
async def create_staff_user(
    body: StaffUserCreate,
    principal: Principal = Depends(require_permission("iam", "create")),
    db: AsyncSession = Depends(get_db),
):
    if body.role_code != "hq_admin" and not body.branch_id:
        raise unprocessable("BRANCH_REQUIRED", "Non-HQ staff must be assigned to a branch")
    u = User(
        email=body.email.lower().strip(),
        full_name=body.full_name.strip(),
        phone=body.phone.strip(),
        password_hash=hash_password(body.password),
        role_code=body.role_code,
        branch_id=None if body.role_code == "hq_admin" else body.branch_id,
        telegram_user_id=body.telegram_user_id,
    )
    db.add(u)
    await db.commit()
    return {"id": str(u.id), "email": u.email}


@router.get("/iam/rbac/matrix")
async def get_rbac_matrix(
    principal: Principal = Depends(require_permission("iam", "view")),
    db: AsyncSession = Depends(get_db),
):
    roles = (await db.execute(select(Role).order_by(Role.code))).scalars().all()
    perms = (await db.execute(select(Permission))).scalars().all()
    perm_map = {p.id: p for p in perms}
    rp_rows = (await db.execute(select(RolePermission))).scalars().all()

    matrix: dict[str, dict[str, dict[str, bool]]] = {}
    for r in roles:
        matrix[r.code] = {m["code"]: {a: False for a in ACTIONS} for m in MODULES}
    for rp in rp_rows:
        role_obj = next((r for r in roles if r.id == rp.role_id), None)
        p = perm_map.get(rp.permission_id)
        if role_obj and p and p.module_code in matrix[role_obj.code]:
            matrix[role_obj.code][p.module_code][p.action_code] = True

    return {
        "modules": MODULES,
        "actions": list(ACTIONS),
        "roles": [{"code": r.code, "name": r.name, "description": r.description, "is_system": r.is_system} for r in roles],
        "matrix": matrix,
    }


@router.put("/iam/rbac/matrix")
async def update_rbac_matrix(
    body: RbacMatrixUpdate,
    principal: Principal = Depends(require_permission("iam", "update")),
    db: AsyncSession = Depends(get_db),
):
    role = (await db.execute(select(Role).where(Role.code == body.role_code))).scalar_one_or_none()
    if not role:
        raise not_found("Role not found")
    if role.code == "hq_admin":
        raise bad_request("SYSTEM_ROLE_PROTECTED", "HQ Admin retains full permissions")

    existing_rps = (await db.execute(select(RolePermission).where(RolePermission.role_id == role.id))).scalars().all()
    for rp in existing_rps:
        await db.delete(rp)
    await db.flush()

    perms = (await db.execute(select(Permission))).scalars().all()
    perm_lookup = {(p.module_code, p.action_code): p.id for p in perms}

    for mod_code, flags in body.permissions.items():
        for act_code, enabled in flags.items():
            if enabled and (mod_code, act_code) in perm_lookup:
                db.add(RolePermission(role_id=role.id, permission_id=perm_lookup[(mod_code, act_code)]))

    await write_audit_log(
        db,
        action="rbac.matrix_updated",
        entity_type="role",
        entity_id=str(role.id),
        actor_id=principal.user.id,
        actor_email=principal.user.email,
        after_json={"role_code": role.code},
    )
    await db.commit()
    return {"status": "updated", "role_code": role.code}


@router.get("/iam/audit-logs")
async def list_audit_logs(
    principal: Principal = Depends(require_permission("iam", "view")),
    db: AsyncSession = Depends(get_db),
):
    q = select(AuditLog).order_by(desc(AuditLog.created_at)).limit(150)
    if principal.effective_branch_id:
        q = q.where((AuditLog.branch_id == principal.effective_branch_id) | (AuditLog.branch_id.is_(None)))
    logs = (await db.execute(q)).scalars().all()
    return {
        "items": [
            {
                "id": str(l.id),
                "action": l.action,
                "entity_type": l.entity_type,
                "entity_id": l.entity_id,
                "actor_email": l.actor_email,
                "ip_address": l.ip_address,
                "correlation_id": l.correlation_id,
                "after_json": l.after_json,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ]
    }


# ── M12 REPORTS (JSON, PDF, XLSX) ───────────────────────────────────────────────
@router.get("/reports/catalog")
async def get_report_catalog(principal: Principal = Depends(require_permission("reports", "view"))):
    return {"items": REPORT_CATALOG}


@router.get("/reports/{report_code}")
async def run_report(
    report_code: str,
    export_format: str = Query(default="json", pattern="^(json|pdf|xlsx)$"),
    locale: str = Query(default="en"),
    principal: Principal = Depends(require_permission("reports", "view")),
    db: AsyncSession = Depends(get_db),
):
    title, cols, rows = await run_report_data(db, report_code, principal.effective_branch_id)
    db.add(
        ReportRun(
            branch_id=principal.effective_branch_id,
            report_code=report_code,
            export_format=export_format,
            requested_by=principal.user.id,
        )
    )
    await db.commit()

    if export_format == "xlsx":
        data = export_report_xlsx(title, cols, rows)
        return Response(
            content=data,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{report_code}.xlsx"'},
        )
    if export_format == "pdf":
        data = export_report_pdf(title, cols, rows, locale=locale)
        return Response(
            content=data,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{report_code}.pdf"'},
        )
    return {"report_code": report_code, "title": title, "columns": cols, "rows": rows}


# ── M11 TELEGRAM WEBHOOK & MINI APP AUTH ────────────────────────────────────────
@router.post("/telegram/webhook")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
):
    """Constant-time secret verification + idempotent update_id + inline Acknowledge/Resolved (BR-TLG-01, FR-070..071)."""
    if not verify_telegram_webhook_secret(x_telegram_bot_api_secret_token):
        raise unauthorized("INVALID_WEBHOOK_SECRET", "Invalid Telegram webhook secret token")

    payload = await request.json()
    update_id = str(payload.get("update_id", ""))
    if not update_id:
        raise bad_request("INVALID_PAYLOAD", "Missing update_id")

    dup = (
        await db.execute(select(TelegramWebhookEvent).where(TelegramWebhookEvent.update_id == update_id))
    ).scalar_one_or_none()
    if dup:
        return {"status": "duplicate_ignored", "update_id": update_id}

    cb = payload.get("callback_query")
    sender_id = str(cb["from"]["id"]) if cb and cb.get("from") else None
    ev = TelegramWebhookEvent(
        update_id=update_id,
        event_type="callback_query" if cb else "message",
        sender_telegram_id=sender_id,
        payload_json=payload,
    )
    db.add(ev)

    if cb and cb.get("data"):
        # Format: ticket:<action>:<ticket_id>
        parts = str(cb["data"]).split(":")
        if len(parts) == 3 and parts[0] == "ticket":
            _, action, tid = parts
            staff = (
                await db.execute(
                    select(User).where(User.telegram_user_id == sender_id, User.is_active.is_(True))
                )
            ).scalar_one_or_none()
            if not staff:
                ev.status = "rejected_unauthorized"
                await db.commit()
                return {"status": "rejected_unauthorized"}
            ticket = (await db.execute(select(SupportTicket).where(SupportTicket.id == uuid.UUID(tid)))).scalar_one_or_none()
            if ticket:
                await update_ticket_status(db, ticket=ticket, action=action, actor=staff, notes="Telegram inline button")

    await db.commit()
    return {"status": "processed", "update_id": update_id}


class MiniAppAuthRequest(BaseModel):
    init_data: str


@router.post("/telegram/miniapp/auth")
async def telegram_miniapp_auth(body: MiniAppAuthRequest, db: AsyncSession = Depends(get_db)):
    parsed = verify_telegram_miniapp_init_data(body.init_data)
    if not parsed:
        raise unauthorized("EXPIRED_INIT_DATA", "Invalid or expired Telegram Mini App initData")
    user_json = json.loads(parsed.get("user", "{}"))
    tg_id = str(user_json.get("id", ""))
    cust = (await db.execute(select(Customer).where(Customer.telegram_user_id == tg_id))).scalar_one_or_none()
    if not cust and tg_id:
        cust = Customer(
            full_name=f"{user_json.get('first_name', 'Guest')} {user_json.get('last_name', '')}".strip(),
            phone=f"tg:{tg_id}",
            telegram_user_id=tg_id,
            telegram_username=user_json.get("username"),
        )
        db.add(cust)
        await db.commit()
    return {"verified": True, "customer_id": str(cust.id) if cust else None, "telegram_user_id": tg_id}


# ── ATTACHMENTS (MAGIC BYTES + 15-MIN PRESIGNED URL) ────────────────────────────
@router.post("/attachments")
async def upload_attachment(
    file: UploadFile = File(...),
    entity_type: str = Query(default="general"),
    entity_id: str = Query(default=""),
    principal: Principal = Depends(get_current_principal),
    db: AsyncSession = Depends(get_db),
):
    data = await file.read()
    key = store_attachment_bytes(file.filename or "upload.bin", file.content_type or "application/octet-stream", data)
    att = Attachment(
        branch_id=principal.effective_branch_id,
        entity_type=entity_type,
        entity_id=entity_id,
        filename=file.filename or "upload.bin",
        content_type=file.content_type or "application/octet-stream",
        size_bytes=len(data),
        storage_key=key,
        uploaded_by=principal.user.id,
    )
    db.add(att)
    await db.commit()
    return {"id": str(att.id), "filename": att.filename, "size_bytes": att.size_bytes}


@router.get("/attachments/{attachment_id}/presigned")
async def get_attachment_presigned(
    attachment_id: uuid.UUID,
    principal: Principal = Depends(get_current_principal),
    db: AsyncSession = Depends(get_db),
):
    att = (await db.execute(select(Attachment).where(Attachment.id == attachment_id))).scalar_one_or_none()
    if not att:
        raise not_found("Attachment not found")
    return {
        "id": str(att.id),
        "filename": att.filename,
        "expires_seconds": 900,
        "url": generate_presigned_url(att.storage_key, 900),
    }


@router.get("/attachments/{attachment_id}/download")
async def download_attachment(
    attachment_id: uuid.UUID,
    principal: Principal = Depends(get_current_principal),
    db: AsyncSession = Depends(get_db),
):
    att = (await db.execute(select(Attachment).where(Attachment.id == attachment_id))).scalar_one_or_none()
    if not att:
        raise not_found("Attachment not found")
    raw = load_attachment_bytes(att.storage_key)
    if raw is None:
        raise not_found("Attachment binary missing")
    return Response(content=raw, media_type=att.content_type)


# ── M14 SYSTEM SETTINGS, HEALTH & BACKUP ────────────────────────────────────────
@router.get("/system/settings")
async def list_system_settings(
    principal: Principal = Depends(require_permission("admin", "view")),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(select(SystemSetting).order_by(SystemSetting.key))).scalars().all()
    rates = (await db.execute(select(ExchangeRate).order_by(desc(ExchangeRate.effective_date)).limit(10))).scalars().all()
    taxes = (await db.execute(select(TaxCode).order_by(TaxCode.code))).scalars().all()
    return {
        "settings": [
            {
                "key": s.key,
                "value": "••••••••" if s.is_secret else s.value,
                "description": s.description,
                "is_secret": s.is_secret,
            }
            for s in rows
        ],
        "exchange_rates": [
            {"id": str(r.id), "from": r.from_currency, "to": r.to_currency, "rate": float(r.rate), "effective_date": r.effective_date.isoformat()}
            for r in rates
        ],
        "tax_codes": [
            {"id": str(t.id), "code": t.code, "name_en": t.name_en, "name_kh": t.name_kh, "rate_pct": float(t.rate_pct), "is_default": t.is_default}
            for t in taxes
        ],
    }


@router.put("/system/settings/{key}")
async def update_system_setting(
    key: str,
    value: str = Query(...),
    principal: Principal = Depends(require_permission("admin", "update")),
    db: AsyncSession = Depends(get_db),
):
    s = (await db.execute(select(SystemSetting).where(SystemSetting.key == key))).scalar_one_or_none()
    if not s:
        s = SystemSetting(key=key, value=value)
        db.add(s)
    else:
        s.value = value
    await db.commit()
    return {"key": s.key, "updated": True}


@router.get("/system/health")
async def system_health_detail(
    principal: Principal = Depends(require_permission("admin", "view")),
    db: AsyncSession = Depends(get_db),
):
    counts = {
        "branches": (await db.execute(select(func.count(Branch.id)))).scalar() or 0,
        "rooms": (await db.execute(select(func.count(Room.id)))).scalar() or 0,
        "bookings": (await db.execute(select(func.count(Booking.id)))).scalar() or 0,
        "catering_orders": (await db.execute(select(func.count(BookingCateringOrder.id)))).scalar() or 0,
        "support_tickets": (await db.execute(select(func.count(SupportTicket.id)))).scalar() or 0,
    }
    seqs = (await db.execute(select(NumberingSequence).order_by(NumberingSequence.doc_type))).scalars().all()
    jobs = (await db.execute(select(ArqJobRun).order_by(desc(ArqJobRun.started_at)).limit(10))).scalars().all()

    backup_dir = Path(settings.BACKUP_DIR)
    backup_files = sorted(backup_dir.glob("*.dump.gz"), key=lambda p: p.stat().st_mtime, reverse=True) if backup_dir.exists() else []

    return {
        "status": "healthy",
        "counts": counts,
        "sequences": [{"doc_type": s.doc_type, "year": s.year, "last_number": s.last_number} for s in seqs],
        "integrations": {
            "POSTGRESQL": "connected",
            "REDIS": "configured",
            "MINIO": "configured",
            "KHQR_ADAPTER": settings.KHQR_MODE,
            "PG_BACKUP": f"ok ({backup_files[0].name})" if backup_files else "standby",
        },
        "recent_jobs": [
            {"job_name": j.job_name, "status": j.status, "affected_count": j.affected_count, "started_at": j.started_at.isoformat()}
            for j in jobs
        ],
    }


@router.post("/system/backup/export")
async def export_backup_manifest(
    principal: Principal = Depends(require_permission("admin", "export")),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    return {
        "status": "ready",
        "timestamp": now.isoformat(),
        "backup_dir": settings.BACKUP_DIR,
        "message": "Automated nightly pg_backup sidecar active with 14-day retention.",
    }
