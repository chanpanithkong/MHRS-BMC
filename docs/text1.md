<<DOC_CONTROL>>
### 2.1 Document Information

| Field | Value |
|---|---|
| Document Identifier | ICTBMC-EMRS-SRS-2026-001 |
| Document Title | Event, Meeting Room & Hall Reservation System (EMRS) — Software Requirements Specification |
| Version | 1.0 (Draft for Stakeholder Review) |
| Date | 30 December 2026 |
| Author | ICT BMC Enterprise Software Engineering Division |
| Architecture Model | Single-Brand, Multi-Branch (`branch_id` scoping; NO multi-tenant SaaS, NO `tenant_id`) |
| Monorepo Layout | 4-folder monorepo (`docs/`, `backend/`, `frontend-admin/`, `frontend-web/`) |
| Target Jurisdiction | Kingdom of Cambodia (`Asia/Phnom_Penh`, EN/KH, USD/KHR, Bakong KHQR) |
| Governing Standard | ISO/IEC/IEEE 29148:2018 |

### 2.2 Approval and Sign-Off

| Role | Name | Organization | Status | Date |
|---|---|---|---|---|
| Executive Sponsor | TBD (Venue Operations Director) | Client Organization | Pending | — |
| Lead Solutions Architect | TBD (Senior Full-Stack Architect) | ICT BMC | Pending | — |
| Product Owner | TBD (Head of Venue & Events) | Client Organization | Pending | — |
| Finance & Tax Adviser | TBD (Licensed Cambodian Tax Adviser) | Client Organization | Pending | — |
| Security & QA Lead | TBD (QA Engineering Lead) | ICT BMC | Pending | — |

### 2.3 Distribution List

- Executive Management & Branch Managers (Phnom Penh Central, Siem Reap Riverside, future branches)
- Backend, Frontend, DevOps and QA Engineering Teams (ICT BMC)
- Kitchen/Pantry Operations Lead and IT/AV Support Lead
- Finance & Accounting Reconciliation Team

### 2.4 Document Conventions

- Mandatory requirements use **shall** (`M`); optional enhancements use **may** (`O`).
- Monetary amounts are stored in USD `NUMERIC(18,4)` with dual KHR display using branch `exchange_rate_override` or global default `NUMERIC(18,8)`.
- All timestamps persist in UTC (`TIMESTAMPTZ`) and render in `Asia/Phnom_Penh` (UTC+07:00).

<<REVISION>>
| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| 1.0 | 30 December 2026 | ICT BMC Enterprise Software Engineering Division | Initial comprehensive ISO/IEC/IEEE 29148 draft covering all 14 EMRS modules, 66 normalized single-brand multi-branch tables, split-hall Redis locking, 15-min ghost release, catering lead times, Table QR hub, door/lobby signage, Bakong KHQR and Telegram Bot workflows. |

<<INTRO>>
### 5.1 Purpose

This Software Requirements Specification (SRS) defines the complete functional, data, API, security, localization, UI/UX, workflow and deployment requirements for the **Event, Meeting Room & Hall Reservation System (EMRS)** — a single-brand, multi-branch venue management platform tailored for Cambodia. It serves as the authoritative blueprint for engineering, QA, deployment and stakeholder sign-off.

### 5.2 Scope

EMRS unifies venue reservation, split-hall conflict management, snacks/coffee-break catering, AV/digital device support, in-room guest services, digital signage, Bakong KHQR payments and Telegram operational bots inside a **4-folder monorepo**:

- **`docs/`** — Architecture documentation (`SRS.md`, `ERD.md`, `API_CONTRACT.md`, `DEPLOYMENT.md`).
- **`backend/`** — Python 3.12+ FastAPI REST API, async SQLAlchemy 2.0, Alembic migrations, PostgreSQL 16, Redis 7 distributed locks and ARQ background worker (`booking_lock.py`, `ghost_release.py`, `catering_service.py`, `it_support_service.py`, `wifi_qr.py`, `khqr_service.py`).
- **`frontend-admin/`** — Next.js App Router (TypeScript, Tailwind CSS, shadcn/ui) staff console with HQ `All Branches` switcher, visual split-hall calendar grid, live pantry prep queue, IT support ticket board, unified USD/KHR billing and daily BEO downloads.
- **`frontend-web/`** — Next.js App Router public booking portal, Telegram Mini App (`/[locale]/book`), In-Room Table QR Hub (`/[locale]/room/[qr_token]`), Door Display Tablet (`/[locale]/display/room/[id]`) and Lobby TV Signage (`/[locale]/display/lobby/[branch_id]`).

**Explicit Out-of-Scope Boundaries:** EMRS is strictly **single-brand, multi-branch** via `branch_id`. Multi-tenant SaaS (`tenant_id`), tenant onboarding, subscription billing and full general-ledger accounting are explicitly out of scope.

### 5.3 Definitions, Acronyms and Abbreviations

| Term / Acronym | Definition |
|---|---|
| ARQ | Async Redis Queue — Python asyncio job scheduler used for 1-min ghost-release sweeps, 30-min pantry alerts and 15-min IT checks. |
| Bakong KHQR | National Bank of Cambodia (NBC) standardized EMVCo QR payment specification supporting USD and KHR settlement. |
| BEO | Banquet Event Order — operational setup sheet detailing room layouts, catering serve times, dietary notes and AV checklists. |
| Ghost-Release | Automated release of a confirmed meeting room booking when the host fails to check in within `ghost_release_mins` (default 15 minutes). |
| Split Hall | A large parent hall (e.g., Grand Ballroom) physically divisible into child halls (Hall A, Hall B) requiring mutual exclusion locks. |
| Table QR Hub | Mobile-first guest web page accessed by scanning an in-room QR card (`/[locale]/room/[qr_token]`) providing Wi-Fi QR, instant snack ordering and 1-tap tech help. |
| WIFI QR | Standard `WIFI:T:WPA;S:<ssid>;P:<password>;;` QR payload natively recognized by iOS and Android cameras. |

### 5.4 References

| Ref | Document / Standard | Relevance |
|---|---|---|
| REF-01 | ISO/IEC/IEEE 29148:2018 | Requirements engineering structure and verification standards. |
| REF-02 | NBC Bakong KHQR Specification | EMVCo dynamic QR payload formatting and MD5 transaction verification. |
| REF-03 | Telegram Bot API & WebApp Mini Apps | Webhook secret verification, inline keyboard callbacks and `initData` HMAC-SHA256 auth. |
| REF-04 | ZXing Wi-Fi Network Config QR Spec | Escaping rules for `WIFI:T:WPA;S:...;P:...;;` payloads. |
| REF-05 | OWASP ASVS v4.0 Level 2 | Authentication, RBAC, session rotation and API security controls. |

<<OVERALL_INTRO>>
### 6.1 Product Perspective

EMRS replaces fragmented spreadsheets, manual phone/Telegram booking threads, paper pantry chits and disconnected door signs with a cohesive, real-time single-brand multi-branch platform. By combining **Redis-locked split-hall scheduling**, **automated ARQ pantry/IT Telegram alerts**, **Bakong KHQR deposits** and an **in-room Table QR guest hub**, venue branches eliminate double-bookings, recover ghost-booked meeting rooms within 15 minutes, boost mid-meeting F&B upsells and resolve AV issues under strict SLAs.

<<OVERALL_REST>>
### 6.3 User Classes and Characteristics

<<USER_CLASSES>>

In addition to authenticated staff roles above, **Event Hosts & Room Guests** interact with `frontend-web` via the Public Booking Portal, Telegram Mini App, Shareable Digital Meeting Brief and In-Room Table QR Hub without needing staff credentials, while **Door Display Tablets & Lobby TVs** authenticate via rotatable `signage_devices.device_token` credentials.

### 6.4 Operating Environment

- **Server Host:** Linux x86_64/ARM64 running Docker Engine 24+ and Docker Compose v2 (cloud VPS or on-premises server).
- **Database & Cache:** PostgreSQL 16 (UTF-8, `Asia/Phnom_Penh` display) and Redis 7 (AOF persistence).
- **Runtime:** Python 3.12+ (FastAPI + Uvicorn + SQLAlchemy 2.0 async + ARQ) and Node.js 20 LTS (Next.js App Router).
- **Client Devices:** Desktop browsers for `frontend-admin`; iOS/Android mobile browsers and Telegram WebView for `frontend-web`; 10–12 inch wall-mounted tablets for Door Displays; 16:9 1080p/4K TVs for Lobby Signage.

### 6.5 Design and Implementation Constraints

1. **Single-Brand, Multi-Branch Only:** Every operational table scopes by `branch_id`; no `tenant_id`, no multi-tenant isolation layer and no SaaS subscription billing.
2. **4-Folder Monorepo:** Strict separation of `docs/`, `backend/`, `frontend-admin/` and `frontend-web/` orchestrated by root `docker-compose.yml`.
3. **Bilingual EN/KH & Dual USD/KHR:** All customer-facing and staff-facing text supports English and Khmer (`Noto Sans Khmer`); all monetary storage uses exact USD `NUMERIC(18,4)` with configurable per-branch KHR conversion.
4. **Bakong KHQR Sandbox Readiness:** Payment adapter must run cleanly in `KHQR_MODE=sandbox` for local development and QA without live bank credentials, switching to production via environment variables.

### 6.6 Assumptions and Dependencies

- Reliable broadband internet is available at each branch for Telegram Bot API, Bakong KHQR callbacks and HQ-to-branch synchronization.
- Each branch maintains three dedicated Telegram supergroups (Booking Alerts, Pantry Prep, IT Support) with the EMRS Bot added as an administrator.
- Regulatory tax rates (illustrative 10% Cambodia VAT) and Bakong merchant credentials will be confirmed by the client's tax adviser and acquiring bank prior to production launch (Appendix M).

<<FR_INTRO>>
Functional requirements are organized by module (`M01`–`M14`). Each requirement carries a unique generated ID (`FR-NNN`), priority (`M` Mandatory or `O` Optional), measurable acceptance criterion, and explicit traceability to API endpoints (`API-*`), database tables and business rules (`BR-*`).
