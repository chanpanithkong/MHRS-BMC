"""End-to-End SRS Acceptance Test Suite for EMRS (Mekong Pavilion Venues)."""

from datetime import datetime, timedelta, timezone
import os
import tempfile

# Use an isolated SQLite async database for fast deterministic pytest execution
_TMP_DB = os.path.join(tempfile.gettempdir(), "emrs_srs_test.db")
if os.path.exists(_TMP_DB):
    os.remove(_TMP_DB)
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TMP_DB}"
os.environ["KHQR_MODE"] = "sandbox"
os.environ["TELEGRAM_WEBHOOK_SECRET"] = "test-tg-secret-2026"

import pyotp
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.core.database import AsyncSessionLocal, Base, engine
from app.main import app
from app.services.seed import seed_database
from app.services.wifi_qr import build_wifi_qr_payload


@pytest_asyncio.fixture(scope="module")
async def client():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as db:
        await seed_database(db)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


async def _login(client: AsyncClient, email: str = "admin@mekongpavilion.com.kh", password: str = "Admin@12345") -> dict:
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


@pytest.mark.asyncio
async def test_health_and_public_storefront(client: AsyncClient):
    r_live = await client.get("/health/live")
    assert r_live.status_code == 200
    r_ready = await client.get("/health/ready")
    assert r_ready.status_code == 200

    sf = await client.get("/api/v1/public/storefront")
    assert sf.status_code == 200
    data = sf.json()
    assert len(data["branches"]) >= 2
    assert len(data["rooms"]) >= 6
    # Verify guest Wi-Fi password is NEVER leaked on public storefront (NFR-30)
    assert "wifi_password" not in str(data)


@pytest.mark.asyncio
async def test_split_hall_mutual_exclusion_and_khqr_checkout(client: AsyncClient):
    """BR-BKG-01: Booking Hall A blocks Grand Ballroom while leaving Hall B bookable; KHQR confirms booking."""
    sf = (await client.get("/api/v1/public/storefront")).json()
    rooms = {r["code"]: r for r in sf["rooms"]}
    hall_a = rooms["PP-HALL-A"]
    hall_b = rooms["PP-HALL-B"]
    ballroom = rooms["PP-BALLROOM"]

    start = (datetime.now(timezone.utc) + timedelta(days=5)).replace(hour=8, minute=0, second=0, microsecond=0)
    end = start + timedelta(hours=4)

    # 1. Book Hall A
    r1 = await client.post(
        "/api/v1/public/bookings",
        json={
            "branch_id": hall_a["branch_id"],
            "room_id": hall_a["id"],
            "event_title": "Split-Hall Test Seminar",
            "slot_type": "morning",
            "start_time": start.isoformat(),
            "end_time": end.isoformat(),
            "headcount": 60,
            "layout_type": "theater",
            "host_name": "Test Host",
            "phone": "+855 12 333 444",
        },
    )
    assert r1.status_code == 200, r1.text
    khqr_id = r1.json()["khqr"]["id"]

    # 2. Attempt to book Parent Grand Ballroom in same slot -> MUST return 409 ROOM_CONFLICT_LOCKED
    r2 = await client.post(
        "/api/v1/public/bookings",
        json={
            "branch_id": ballroom["branch_id"],
            "room_id": ballroom["id"],
            "event_title": "Conflicting Full Ballroom Gala",
            "slot_type": "morning",
            "start_time": start.isoformat(),
            "end_time": end.isoformat(),
            "headcount": 150,
            "layout_type": "banquet",
            "host_name": "Conflict Host",
            "phone": "+855 12 555 666",
        },
    )
    assert r2.status_code == 409
    assert r2.json()["error"]["code"] == "ROOM_CONFLICT_LOCKED"

    # 3. Booking Sibling Hall B in same slot -> MUST SUCCEED
    r3 = await client.post(
        "/api/v1/public/bookings",
        json={
            "branch_id": hall_b["branch_id"],
            "room_id": hall_b["id"],
            "event_title": "Parallel Hall B Workshop",
            "slot_type": "morning",
            "start_time": start.isoformat(),
            "end_time": end.isoformat(),
            "headcount": 50,
            "layout_type": "theater",
            "host_name": "Sibling Host",
            "phone": "+855 12 777 888",
        },
    )
    assert r3.status_code == 200, r3.text

    # 4. Settle Bakong KHQR sandbox deposit -> confirms booking
    r_pay = await client.post(f"/api/v1/public/khqr/{khqr_id}/simulate")
    assert r_pay.status_code == 200
    assert r_pay.json()["status"] == "paid"


@pytest.mark.asyncio
async def test_table_qr_hub_wifi_snacks_and_tech_help(client: AsyncClient):
    """BR-SUP-01, BR-SUP-02, BR-CAT-04: Table QR returns ZXing Wi-Fi payload, instant snacks & 1-tap tech help."""
    assert build_wifi_qr_payload("Mekong;Net", "P@ss:word") == r"WIFI:T:WPA;S:Mekong\;Net;P:P@ss\:word;;"

    hub = await client.get("/api/v1/public/table-hub/qr-pp-hall-a-2026")
    assert hub.status_code == 200
    hdata = hub.json()
    assert hdata["wifi"]["qr_payload"].startswith("WIFI:T:WPA;S:MekongPavilion-BKK1;")
    assert len(hdata["instant_snacks"]) >= 2

    snack_item = hdata["instant_snacks"][0]
    r_sn = await client.post(
        "/api/v1/public/table-hub/qr-pp-hall-a-2026/snacks",
        json={"items": [{"catering_item_id": snack_item["id"], "qty": 3}], "dietary_notes": "Less ice"},
    )
    assert r_sn.status_code == 200
    assert r_sn.json()["pantry_alert_dispatched"] is True

    r_th = await client.post(
        "/api/v1/public/table-hub/qr-pp-hall-a-2026/tech-help",
        json={"issue_type": "av_issue", "description": "HDMI projector no signal"},
    )
    assert r_th.status_code == 200
    assert r_th.json()["ticket_no"].startswith("TKT-")


@pytest.mark.asyncio
async def test_catering_lead_time_violation(client: AsyncClient):
    """BR-CAT-01: Pre-order catering item with 120m lead_time rejected when serve_time is 30m away."""
    auth = await _login(client)
    hdr = {"Authorization": f"Bearer {auth['access_token']}"}
    items = (await client.get("/api/v1/catering/items", headers=hdr)).json()["items"]
    heavy = next(i for i in items if i["lead_time_mins"] >= 120)
    rooms = (await client.get("/api/v1/rooms", headers=hdr)).json()["items"]

    resp = await client.post(
        "/api/v1/catering/orders",
        headers=hdr,
        json={
            "room_id": rooms[0]["id"],
            "order_source": "pre_order",
            "serve_time": (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat(),
            "headcount": 20,
            "items": [{"catering_item_id": heavy["id"], "qty": 20}],
        },
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "LEAD_TIME_VIOLATION"


@pytest.mark.asyncio
async def test_refund_segregation_of_duties_and_balanced_journal(client: AsyncClient):
    """BR-IAM-02 & FR-069: Creator cannot approve own refund; double-entry journal is balanced."""
    admin = await _login(client, "admin@mekongpavilion.com.kh")
    mgr = await _login(client, "manager.pp@mekongpavilion.com.kh")
    hdr_admin = {"Authorization": f"Bearer {admin['access_token']}"}
    hdr_mgr = {"Authorization": f"Bearer {mgr['access_token']}"}

    bkgs = (await client.get("/api/v1/bookings", headers=hdr_admin)).json()["items"]
    ref = await client.post(
        "/api/v1/billing/refunds",
        headers=hdr_admin,
        json={"booking_id": bkgs[0]["id"], "amount_usd": "50.00", "reason": "Partial cancellation"},
    )
    assert ref.status_code == 200
    ref_id = ref.json()["id"]

    # Self-approval MUST fail with 403 SELF_APPROVAL_FORBIDDEN
    r_self = await client.post(f"/api/v1/billing/refunds/{ref_id}/approve", headers=hdr_admin)
    assert r_self.status_code == 403
    assert r_self.json()["error"]["code"] == "SELF_APPROVAL_FORBIDDEN"

    # Different authorized approver MUST succeed
    r_ok = await client.post(f"/api/v1/billing/refunds/{ref_id}/approve", headers=hdr_mgr)
    assert r_ok.status_code == 200
    assert r_ok.json()["status"] == "approved"

    # Double-entry journal equality check
    j = await client.get("/api/v1/billing/journal", headers=hdr_admin)
    assert j.status_code == 200
    assert j.json()["balanced"] is True
    assert j.json()["total_debit_usd"] == j.json()["total_credit_usd"]


@pytest.mark.asyncio
async def test_security_magic_bytes_refresh_replay_and_totp(client: AsyncClient):
    """SEC-02, SEC-04, SEC-004, SEC-005: Spoofed file rejected, valid PDF presigned, refresh replay revoked, TOTP works."""
    auth = await _login(client, "finance.pp@mekongpavilion.com.kh")
    hdr = {"Authorization": f"Bearer {auth['access_token']}"}

    # Spoofed .pdf file rejected
    bad_up = await client.post(
        "/api/v1/attachments",
        headers=hdr,
        files={"file": ("spoof.pdf", b"NOT_A_REAL_PDF_HEADER", "application/pdf")},
    )
    assert bad_up.status_code == 400
    assert bad_up.json()["error"]["code"] == "ERR_INVALID_FILE_SIGNATURE"

    # Valid PDF accepted + 15-min presigned URL
    good_up = await client.post(
        "/api/v1/attachments",
        headers=hdr,
        files={"file": ("receipt.pdf", b"%PDF-1.4\n%test\n", "application/pdf")},
    )
    assert good_up.status_code == 200
    att_id = good_up.json()["id"]
    pre = await client.get(f"/api/v1/attachments/{att_id}/presigned", headers=hdr)
    assert pre.status_code == 200
    assert pre.json()["expires_seconds"] == 900

    # TOTP 2FA setup & enable
    setup = (await client.post("/api/v1/auth/mfa/setup", headers=hdr)).json()
    code = pyotp.TOTP(setup["secret"]).now()
    en = await client.post("/api/v1/auth/mfa/enable", headers=hdr, json={"code": code})
    assert en.status_code == 200
    assert en.json()["mfa_enabled"] is True

    # Disable MFA so user remains usable for demo
    dis = await client.post("/api/v1/auth/mfa/disable", headers=hdr, json={"code": pyotp.TOTP(setup["secret"]).now()})
    assert dis.status_code == 200

    # Refresh token rotation & replay detection
    rt1 = auth["refresh_token"]
    rot = await client.post("/api/v1/auth/refresh", json={"refresh_token": rt1})
    assert rot.status_code == 200
    replay = await client.post("/api/v1/auth/refresh", json={"refresh_token": rt1})
    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "TOKEN_REUSE_DETECTED"


@pytest.mark.asyncio
async def test_telegram_webhook_security_and_reports_export(client: AsyncClient):
    """BR-TLG-01 & FR-075: Telegram secret verification + idempotent update_id; PDF & XLSX report downloads."""
    bad_wh = await client.post(
        "/api/v1/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "wrong-secret"},
        json={"update_id": 999001},
    )
    assert bad_wh.status_code == 401

    ok_wh = await client.post(
        "/api/v1/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "test-tg-secret-2026"},
        json={"update_id": 999001, "message": {"text": "ping"}},
    )
    assert ok_wh.status_code == 200
    assert ok_wh.json()["status"] == "processed"

    dup_wh = await client.post(
        "/api/v1/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "test-tg-secret-2026"},
        json={"update_id": 999001, "message": {"text": "ping"}},
    )
    assert dup_wh.status_code == 200
    assert dup_wh.json()["status"] == "duplicate_ignored"

    admin = await _login(client)
    hdr = {"Authorization": f"Bearer {admin['access_token']}"}
    pdf = await client.get("/api/v1/reports/RPT-01?export_format=pdf&locale=en", headers=hdr)
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF-")

    xlsx = await client.get("/api/v1/reports/RPT-14?export_format=xlsx", headers=hdr)
    assert xlsx.status_code == 200
    assert xlsx.content[:2] == b"PK"


@pytest.mark.asyncio
async def test_extended_srs_calendar_attendees_holidays_qr_card_and_sla(client: AsyncClient):
    """FR-011, FR-019, FR-021, FR-038, FR-039, FR-056, FR-073: Extended SRS endpoints."""
    admin = await _login(client)
    hdr = {"Authorization": f"Bearer {admin['access_token']}"}

    # Split-Hall Calendar Grid (FR-038)
    cal = await client.get("/api/v1/bookings/calendar", headers=hdr)
    assert cal.status_code == 200
    assert len(cal.json()["rows"]) >= 6

    # Printable Table QR Tent Card PDF (FR-019)
    rooms = (await client.get("/api/v1/rooms", headers=hdr)).json()["items"]
    qr_pdf = await client.get(f"/api/v1/rooms/{rooms[0]['id']}/qr-card-pdf", headers=hdr)
    assert qr_pdf.status_code == 200
    assert qr_pdf.content.startswith(b"%PDF-")

    # Attendee Roster & Check-In (FR-039)
    bkgs = (await client.get("/api/v1/bookings", headers=hdr)).json()["items"]
    att = await client.post(
        f"/api/v1/bookings/{bkgs[0]['id']}/attendees",
        headers=hdr,
        json={"full_name": "Guest Delegate", "dietary_note": "Halal"},
    )
    assert att.status_code == 200
    chk = await client.post(f"/api/v1/bookings/attendees/{att.json()['id']}/checkin", headers=hdr)
    assert chk.status_code == 200
    assert chk.json()["checked_in"] is True

    # Holidays, SLA Policies & Telegram Templates
    hols = await client.get("/api/v1/branches/holidays", headers=hdr)
    assert hols.status_code == 200 and len(hols.json()["items"]) >= 2

    slas = await client.get("/api/v1/support/sla-policies", headers=hdr)
    assert slas.status_code == 200 and len(slas.json()["items"]) >= 5

    tpls = await client.get("/api/v1/telegram/templates", headers=hdr)
    assert tpls.status_code == 200 and len(tpls.json()["items"]) >= 3

