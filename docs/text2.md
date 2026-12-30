<<LOCALIZATION>>
### 9.2 Cambodia Localization, Bilingual UI and Dual-Currency Rules

| ID | Area | Specification |
|---|---|---|
| LOC-01 | Bilingual Routing | Both `frontend-admin` and `frontend-web` implement `[locale]` App Router segments (`/en/...` and `/kh/...`) via `next-intl` with persistent user preference and instant navbar toggle. |
| LOC-02 | Khmer Typography | All web views, door tablets, lobby signage and generated BEO/invoice PDFs embed **Noto Sans Khmer** with minimum `1.5` line-height so stacked Khmer subscripts render without clipping. |
| LOC-03 | Bilingual Master Data | Branches (`name_en`/`name_kh`, `parking_info_en`/`parking_info_kh`), rooms, catering items, equipment items, templates and signage announcements store both English and Khmer columns. |
| LOC-04 | Dual Currency (USD & KHR) | Base prices are stored in USD `NUMERIC(18,4)`. KHR equivalents are computed via `COALESCE(branches.exchange_rate_override, global_exchange_rate)` (e.g. `4,100` KHR/USD in Phnom Penh Central, `4,120` in Siem Reap Riverside). |
| LOC-05 | Digital vs. Cash KHR Rounding | Bakong KHQR KHR payments encode exact integer Riel (`ROUND(usd * rate, 0)`, e.g. `906,510 KHR`), while physical cash KHR rounds to the nearest `100 KHR` banknote with variance logged to account `6890`. |
| LOC-06 | Cambodia Tax Configuration | VAT (illustrative `10%` example in `tax_codes`) is strictly configurable and never hard-coded; corporate invoices display `customers.tax_id` (TIN) and dual USD/KHR totals per Cambodian tax-invoice conventions (adviser confirmation required, Appendix M). |
| LOC-07 | Time Zone & Phone Format | All operational schedules, operating hours, slot windows and BEO dates operate in `Asia/Phnom_Penh` (UTC+07:00). Phone validation accepts Cambodian `+855` / `0xx` prefixes. |
| LOC-08 | Cambodian Public Holidays | `branch_holidays` supports Khmer New Year, Pchum Ben, Water Festival and branch-specific closures blocking new reservations when `is_closed = true`. |

<<DB_101>>
### 10.1 Schema Architecture and Single-Brand Scoping

EMRS uses a single PostgreSQL 16 database with **66 normalized tables**, UUID v4 primary keys, explicit foreign keys, composite operational indexes and **no `tenant_id`**. Multi-branch isolation is enforced cleanly through `branch_id` foreign keys on all operational tables, combined with FastAPI dependency injection that constrains non-`hq_admin` users to `current_user.branch_id`.

<<DB_103>>
### 10.3 Indexing, Uniqueness and Performance Strategy

- **Overlap & Calendar Indexes:** Composite indexes on `bookings(branch_id, room_id, effective_block_start, effective_block_end)` where `status IN ('pending','confirmed','checked_in')` accelerate split-hall availability and conflict checks.
- **Queue & Telemetry Indexes:** Indexes on `booking_catering_orders(branch_id, status, serve_time)`, `support_tickets(branch_id, status, created_at)` and `khqr_transactions(md5_hash)` ensure sub-250 ms live boards and payment polling.
- **Unique Security Tokens:** Unique B-tree indexes on `rooms.qr_token`, `bookings.checkin_token`, `digital_meeting_briefs.share_token`, `signage_devices.device_token` and `telegram_webhook_events.update_id`.

<<DB_104>>
### 10.4 Concurrency Control, Redis Locks and Transaction Boundaries

1. **Split-Hall Booking Lock (`booking_lock.py`):** Acquires sorted Redis locks (`lock:room:{uuid}`, TTL 10s) for the target room plus its parent hall (if child) or all child halls (if parent), then runs a PostgreSQL transaction verifying zero active booking or maintenance overlaps across `[effective_block_start, effective_block_end]`.
2. **Optimistic Locking:** Mutable master and document tables include `row_version` checked on `PATCH` updates to prevent lost updates (`HTTP 409 STALE_VERSION`).
3. **Atomic Numbering & Financials:** Document numbers (`numbering_sequences`) and invoice/payment balance recalculations execute inside single PostgreSQL transactions using `SELECT ... FOR UPDATE`.

<<ARCH>>
### 12.1 Architecture Overview and 4-Folder Monorepo

EMRS is structured as a **4-folder monorepo** (`docs/`, `backend/`, `frontend-admin/`, `frontend-web/`) orchestrated by a root `docker-compose.yml`. Separating `frontend-admin` (staff operations) from `frontend-web` (public booking, Telegram Mini App, Table QR hub and signage kiosks) keeps public bundles lightweight, isolates staff auth cookies/tokens and allows independent scaling.

### 12.2 Backend Service Layer (`backend/app/services/`)

- **`booking_lock.py`:** Sorted Redis distributed locks + PostgreSQL split-hall overlap verification + setup/teardown buffers.
- **`ghost_release.py`:** ARQ 1-minute cron sweeping eligible unchecked-in confirmed bookings past `ghost_release_mins` (15m) -> `auto_released` + Telegram notice.
- **`catering_service.py`:** Enforces `lead_time_mins` and `min_qty`, manages Table QR instant menu filtering and schedules T-30m Telegram pantry prep alerts.
- **`it_support_service.py`:** Schedules T-15m Telegram IT AV tech-check alerts and dispatches 1-tap support ticket pings with inline `Acknowledge`/`Resolved` buttons.
- **`wifi_qr.py`:** Formats ZXing-compliant `WIFI:T:WPA;S:<ssid>;P:<password>;;` payloads and Digital Meeting Brief payloads.
- **`khqr_service.py`:** Abstract Bakong KHQR adapter supporting `sandbox` (deterministic mock + test trigger) and `production` (NBC Bakong Open API).

### 12.5 Deployment and Runtime Operations

All six runtime containers (`postgres`, `redis`, `backend`, `arq-worker`, `frontend-admin`, `frontend-web`) run behind a TLS 1.3 reverse proxy (Nginx/Caddy) with health probes (`/api/v1/health/live`, `/api/v1/health/ready`), structured JSON logs and automated nightly `pg_dump` backups.

<<UI_141>>
### 14.1 Navigation Architecture and Dual-Frontend Layout

`frontend-admin` provides a persistent top navbar featuring the **Global Branch Switcher** (`All Branches` for `hq_admin`; locked branch pill for branch staff), global search (`Ctrl+K`), EN/KH switcher and notification bell. `frontend-web` delivers clean, zero-clutter guest routes (`/book`, `/room/[qr_token]`, `/brief/[share_token]`, `/display/room/[id]`, `/display/lobby/[branch_id]`).

<<UI_SIDEBAR>>

<<API_INTRO>>
All REST endpoints are versioned under `/api/v1/`, accept and return UTF-8 JSON, support `Idempotency-Key` headers on mutating financial/booking actions and expose interactive OpenAPI 3.1 documentation at `/api/v1/docs`.

<<API_EXAMPLES>>
### 15.26 Representative API Request and Response Examples

#### 1. Create Split-Hall Booking with Pre-Order Catering & AV (`POST /api/v1/bookings`)
```json
{
  "branch_id": "11111111-1111-4111-8111-111111111101",
  "room_id": "22222222-2222-4222-8222-222222222202",
  "customer_id": "33333333-3333-4333-8333-333333333301",
  "title": "Bayon Digital Q4 Summit",
  "start_time": "2026-12-30T08:00:00+07:00",
  "end_time": "2026-12-30T12:00:00+07:00",
  "slot_type": "morning",
  "headcount": 40,
  "catering_order": {
    "serve_time": "2026-12-30T10:00:00+07:00",
    "dietary_notes": "4 Vegetarian, No Peanuts",
    "items": [
      {"item_id": "44444444-4444-4444-8444-444444444401", "qty": 40},
      {"item_id": "44444444-4444-4444-8444-444444444402", "qty": 2}
    ]
  },
  "equipment_addons": [
    {"equipment_id": "55555555-5555-4555-8555-555555555501", "qty": 1},
    {"equipment_id": "55555555-5555-4555-8555-555555555502", "qty": 2}
  ]
}
```
**201 Created Response (Excerpt):**
```json
{
  "doc_no": "BKG-2026-0001",
  "status": "pending",
  "room_fee_usd": "340.0000",
  "catering_fee_usd": "230.0000",
  "equipment_fee_usd": "100.0000",
  "tax_usd": "67.0000",
  "total_usd": "737.0000",
  "exchange_rate": "4100.00000000",
  "total_khr": "3021700.0000",
  "deposit_usd": "221.1000"
}
```

#### 2. In-Room Table QR 1-Tap Tech Help (`POST /api/v1/public/room/report-issue`)
```json
{
  "qr_token": "rm_pp_ha_9f8e7d6c5b4a",
  "type": "av_issue",
  "note": "HDMI cable at podium not detecting MacBook"
}
```
**201 Created Response:**
```json
{
  "doc_no": "TKT-2026-0001",
  "status": "open",
  "sla_target_mins": 3,
  "telegram_pinged": true
}
```

<<RBAC_EXTRA>>
### 16.3 Branch Scoping Enforcement

- **`hq_admin`:** `users.branch_id IS NULL`. May view aggregated `All Branches` data or switch active session context to any single branch via `POST /api/v1/auth/switch-branch`.
- **`branch_manager`, `receptionist`, `kitchen`, `it_support`, `finance_officer`:** Must have a non-null `users.branch_id` (except HQ-assigned `finance_officer` if granted global scope). Every list, get, create and update query automatically injects `branch_id = current_user.branch_id`.

### 16.4 Field-Level & Sensitive Data Restrictions

- `branches.wifi_password` is restricted to `hq_admin`, `branch_manager`, `it_support` and authorized in-room `qr_token` / paired door tablet feeds.
- `system_settings` rows marked `is_secret = true` (e.g., `BAKONG_TOKEN`, `TELEGRAM_BOT_TOKEN`) are masked in all API responses.

### 16.5 Segregation of Duties

- **Refunds:** `refunds.approved_by` must not equal `refunds.created_by`.
- **Accounting Export Reopen:** Re-opening a locked `accounting_export_batches` record requires `hq_admin` or `finance_officer` with a mandatory audited reason.

<<VALIDATION>>
| Rule ID | Field / Scope | Validation Specification |
|---|---|---|
| VR-01 | Monetary Fields | `NUMERIC(18,4)`, non-negative; rejected if client attempts to override backend-calculated totals. |
| VR-02 | Split-Hall Depth | `rooms.parent_room_id` cannot reference `rooms.id` or a room that itself has a non-null `parent_room_id`. |
| VR-03 | Time Range | `end_time > start_time`; minimum 60-minute duration for hourly bookings; within branch operating hours. |
| VR-04 | Catering Lead Time | `serve_time - NOW() >= catering_items.lead_time_mins` and `qty >= min_qty` on all pre-orders. |
| VR-05 | Headcount | `1 <= bookings.headcount <= COALESCE(room_layouts.max_capacity, rooms.capacity)`. |
| VR-06 | Phone Format | Validated E.164 Cambodian phone (`+855[1-9][0-9]{7,8}`) or normalized local `0[1-9][0-9]{7,8}`. |

<<ERRORS>>
All API errors return a uniform JSON envelope: `{"error": {"code": "ERROR_CODE", "message": "...", "details": {}, "correlation_id": "..."}}`.

| HTTP | Error Code | Trigger Condition |
|---|---|---|
| 400 | `INVALID_PAYLOAD` | Malformed JSON or unsupported currency code. |
| 401 | `UNAUTHORIZED` / `EXPIRED_INIT_DATA` | Missing/expired JWT, invalid Telegram webhook secret or stale Mini App `initData`. |
| 403 | `FORBIDDEN` / `SELF_APPROVAL_FORBIDDEN` | Missing RBAC permission, cross-branch access attempt or refund self-approval. |
| 404 | `NOT_FOUND` | Unknown UUID, rotated `qr_token` or invalid `share_token`. |
| 409 | `ROOM_CONFLICT_LOCKED` | Target room, parent hall, child hall or buffer overlaps an active booking or maintenance block. |
| 409 | `INSUFFICIENT_EQUIPMENT` | Requested portable AV quantity exceeds available branch pool for the slot. |
| 409 | `STALE_VERSION` / `INVALID_STATE` | Optimistic lock mismatch or illegal status transition. |
| 422 | `LEAD_TIME_VIOLATION` | Catering pre-order item violates `lead_time_mins` or `min_qty`. |
| 422 | `BRANCH_HOLIDAY_CLOSED` | Booking date falls on a closed branch holiday. |
| 423 | `ACCOUNT_LOCKED` | Five consecutive failed staff logins triggered 15-minute lockout. |
| 429 | `RATE_LIMITED` | Public Table QR or booking endpoint exceeded sliding-window rate limit. |

<<SEC_INTRO>>
Security controls follow OWASP ASVS Level 2 tailored for Cambodia hospitality operations, protecting staff JWT sessions, single-brand branch isolation, Bakong KHQR credentials, Telegram webhooks and unauthenticated in-room QR endpoints.

<<RPT_INTRO>>
All 20 operational, catering, IT SLA, signage and financial reports enforce `branch_id` scoping (with `All Branches` aggregation available to `hq_admin`), render Khmer Unicode via **Noto Sans Khmer** in PDF exports and run asynchronously via ARQ for large date ranges.

<<INTEGRATION>>
| ID | External System | Direction | Protocol & Auth | Purpose |
|---|---|---|---|---|
| INT-01 | NBC Bakong KHQR Open API | Bidirectional | HTTPS REST + MD5 status poll / Webhook + Bearer Token (`sandbox` & `production`) | Dynamic USD/KHR QR generation and real-time deposit/balance settlement verification. |
| INT-02 | Telegram Bot API | Outbound | HTTPS REST (`BOT_TOKEN`) | Dispatch branch booking alerts, 30-min pantry prep alerts, 15-min IT tech checks, ghost-release notices and 1-tap support tickets with inline buttons. |
| INT-03 | Telegram Webhook | Inbound | HTTPS POST (`X-Telegram-Bot-Api-Secret-Token`) | Receive inline `Acknowledge` / `Resolved` ticket callbacks idempotently via `update_id`. |
| INT-04 | Telegram Mini App (WebView) | Inbound | WebApp `initData` HMAC-SHA256 | Zero-friction guest booking and Digital Meeting Brief access inside Telegram. |
| INT-05 | External Accounting Software | Outbound | Daily balanced CSV / XLSX file export or pull API | Import branch-scoped balanced debit/credit revenue, deposit, VAT and refund journals. |
| INT-06 | SMTP / Transactional Email | Outbound | TLS SMTP / REST API | Send booking confirmations, Digital Meeting Brief links, VAT invoice PDFs and password resets. |

<<AC_INTRO>>
Every functional requirement (`FR-001` through the end of Section 7) maps 1-to-1 to a verifiable acceptance test (`AT-NNN`) below. Release sign-off requires 100% pass on all Mandatory (`M`) criteria.

<<TS_INTRO>>
The test scenarios below verify positive flows, negative guards, edge cases, dual-currency calculations and concurrent Redis split-hall locking. Automated pytest smoke tests cover split-hall overlap prevention, catering lead-time enforcement and support ticket creation.

<<PHASES>>
| Phase | Scope | Key Deliverables |
|---|---|---|
| Phase 1 — Core Foundation & Split-Hall Booking | `BRN`, `RMH`, `CUS`, `BKG`, `IAM`, `ADM` | 4-folder monorepo, `docker-compose.yml`, Alembic schema + seed (2 branches, Grand Ballroom + Hall A/B, 2 meeting rooms), Redis `booking_lock.py`, Admin calendar & Public booking portal. |
| Phase 2 — Catering, AV Support, KHQR & Telegram | `DSH`, `CAT`, `EQP`, `SUP`, `BIL`, `TLG` | Pantry queue, 30-min pantry alerts, 15-min IT tech checks, Table QR Hub (`wifi_qr.py`, instant snacks, 1-tap tech help), Bakong KHQR sandbox/production adapter, Telegram inline callbacks. |
| Phase 3 — Digital Signage, BEO & Analytics | `SIG`, `RPT` | Room Door Display Tablet (`Green`/`Red` + check-in), Lobby Signage TV board, Daily BEO PDF/XLSX, 20 reports, daily balanced accounting journal export. |

<<RISKS>>
| Risk ID | Risk Description | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| RK-01 | Split-hall race condition double-booking Hall A and Grand Ballroom simultaneously | Medium | High | Sorted Redis distributed locks (`booking_lock.py`) + PostgreSQL transaction overlap checks + automated concurrency pytest. |
| RK-02 | Branch internet outage disrupting Telegram Bot alerts or Bakong KHQR verification | Medium | High | Exponential backoff delivery retries (`notification_deliveries`), local Cash USD/KHR fallback and manual reception confirmation. |
| RK-03 | Khmer font garbling in BEO and VAT invoice PDFs | Medium | Medium | Bundle `Noto Sans Khmer` inside backend PDF container and validate Khmer rendering in CI. |
| RK-04 | Unauthorized user clicking Telegram inline `Resolved` button in group | Low | Medium | Strict `sender_telegram_id` verification against active branch `users` table before mutating ticket status. |
| RK-05 | Stale door tablet showing room Available when actually Occupied | Low | Medium | 15-second live polling/SSE plus 60-second heartbeat monitoring flagging offline tablets within 5 minutes. |
