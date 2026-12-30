<<APP_A>>
### A.1 Reference Root `docker-compose.yml`

```yaml
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: ${POSTGRES_DB:-emrs}
      POSTGRES_USER: ${POSTGRES_USER:-emrs_app}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-changeme}
      TZ: Asia/Phnom_Penh
    volumes:
      - pg_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-emrs_app} -d ${POSTGRES_DB:-emrs}"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    command: ["redis-server", "--appendonly", "yes"]
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  backend:
    build: ./backend
    env_file: ./backend/.env
    depends_on:
      postgres: { condition: service_healthy }
      redis: { condition: service_healthy }
    ports: ["8000:8000"]

  arq-worker:
    build: ./backend
    command: ["arq", "app.worker.WorkerSettings"]
    env_file: ./backend/.env
    depends_on:
      postgres: { condition: service_healthy }
      redis: { condition: service_healthy }

  frontend-admin:
    build: ./frontend-admin
    env_file: ./frontend-admin/.env
    depends_on: [backend]
    ports: ["3001:3000"]

  frontend-web:
    build: ./frontend-web
    env_file: ./frontend-web/.env
    depends_on: [backend]
    ports: ["3000:3000"]

volumes:
  pg_data:
  redis_data:
```

<<APP_G>>
| Document Type | Prefix | Format Pattern | Example | Reset Policy |
|---|---|---|---|---|
| Room/Hall Booking | `BKG` | `BKG-{YYYY}-{NNNN}` | `BKG-2026-0001` | Annual (1 Jan Asia/Phnom_Penh) |
| Catering Order | `CAT` | `CAT-{YYYY}-{NNNN}` | `CAT-2026-0001` | Annual |
| Unified Invoice | `INV` | `INV-{YYYY}-{NNNN}` | `INV-2026-0001` | Annual |
| Payment Receipt | `PAY` | `PAY-{YYYY}-{NNNN}` | `PAY-2026-0001` | Annual |
| Refund Voucher | `REF` | `REF-{YYYY}-{NNNN}` | `REF-2026-0001` | Annual |
| Support Ticket | `TKT` | `TKT-{YYYY}-{NNNN}` | `TKT-2026-0001` | Annual |
| Banquet Event Order | `BEO` | `BEO-{YYYY}-{NNNN}` | `BEO-2026-0030` | Annual |
| Accounting Export Batch | `EXP` | `EXP-{YYYY}-{NNNN}` | `EXP-2026-0001` | Annual |

<<APP_I>>
### I.1 Seeded Reference Branches & Rooms (Fictional Brand: Mekong Pavilion Venues)

| Branch Code | Name (EN / KH) | Exchange Rate | Guest Wi-Fi SSID | Rooms Seeded |
|---|---|---|---|---|
| `BCH-PP-01` | Phnom Penh Central (BKK1) / សាខាភ្នំពេញកណ្តាល | `4,100` KHR/USD | `MekongPavilion-BKK1` | Grand Ballroom (200 cap, parent) -> Hall A (100), Hall B (100); Angkor Boardroom (16); Kulen Meeting Room (10) |
| `BCH-SR-01` | Siem Reap Riverside / សាខាសៀមរាបមាត់ស្ទឹង | `4,120` KHR/USD | `MekongPavilion-SR` | Bayon Conference Hall (80 cap); Apsara Meeting Room (12) |

### I.2 Worked End-to-End Sample Scenario (`BKG-2026-0001`)

- **Host:** Sokha Chan (Bayon Digital Co., Ltd., `+855 12 884 210`, Phnom Penh Central `BCH-PP-01`, rate `4,100` KHR/USD, VAT `10%` illustrative example).
- **Room:** Hall A (Mekong Wing), `morning` slot (`08:00–12:00`, 4 hours, ±30m setup/teardown buffers -> effective block `07:30–12:30`; automatically locks Grand Ballroom while Hall B remains available).
- **Room Fee:** `$340.00` (`1,394,000 KHR`).
- **Pre-Order Catering (`CAT-2026-0001`, serve `10:00`, `4 Vegetarian, No Peanuts`):**
  - 40 × Khmer Coffee Break Set (`$4.50` `per_person`, `lead_time_mins=120`) = `$180.00`
  - 2 × Seasonal Fruit Platter (`$25.00` `per_tray`, `lead_time_mins=60`) = `$50.00`
  - Catering Subtotal = `$230.00` (`943,000 KHR`).
- **AV Equipment Add-Ons (4 hours):**
  - 1 × 4K Video Conferencing Bar (`$15.00/hr` × 4h) = `$60.00`
  - 2 × Wireless Lapel Microphone (`$5.00/hr` × 4h × 2) = `$40.00`
  - Equipment Subtotal = `$100.00` (`410,000 KHR`).
- **Initial Booking Total:** Subtotal `$670.00` + VAT 10% (`$67.00`) = **`$737.00 USD`** (**`3,021,700 KHR`**).
- **30% Bakong KHQR Deposit:** `$737.00 × 0.30` = **`$221.10 USD`** (**`906,510 KHR`**) -> settles via KHQR, confirming booking.
- **Mid-Meeting Table QR Snack Reorder (`CAT-2026-0002`, `order_source=table_qr`):**
  - 10 × Iced Khmer Latte (`$2.50`, `lead_time_mins=10`) + 10 × Bottled Mineral Water (`$1.00`, `lead_time_mins=5`) = `$35.00` + `$3.50` VAT = **`$38.50 USD`** (**`157,850 KHR`**).
- **Final Unified Invoice (`INV-2026-0001`):** Subtotal `$705.00` + VAT `$70.50` = **`$775.50 USD`** (**`3,179,550 KHR`**); less `$221.10` deposit = **`$554.40 USD`** (`2,273,040 KHR`) balance due.

<<APP_J>>
| Variable | Service | Example / Default | Secret? | Purpose |
|---|---|---|---|---|
| `DATABASE_URL` | backend, arq-worker | `postgresql+asyncpg://emrs_app:...@postgres:5432/emrs` | Yes | Async SQLAlchemy 2.0 PostgreSQL connection string. |
| `REDIS_URL` | backend, arq-worker | `redis://redis:6379/0` | No | Distributed split-hall locks, rate limits and ARQ queue. |
| `JWT_SECRET_KEY` | backend | `<64-char-hex>` | Yes | HS256/RS256 signing key for staff access & refresh tokens. |
| `GLOBAL_EXCHANGE_RATE_KHR` | backend | `4100` | No | Default USD-to-KHR rate when branch override is NULL. |
| `KHQR_MODE` | backend | `sandbox` (`sandbox` \| `production`) | No | Switches Bakong KHQR adapter between sandbox mock and live NBC API. |
| `BAKONG_MERCHANT_ID` | backend | `mekong_pavilion@bkrt` | Yes | Bakong merchant account ID (required in production). |
| `BAKONG_API_TOKEN` | backend | `<nbc-bearer-token>` | Yes | NBC Bakong Open API bearer token (required in production). |
| `TELEGRAM_BOT_TOKEN` | backend, arq-worker | `<botfather-token>` | Yes | Telegram Bot API token for alerts and Mini App HMAC verification. |
| `TELEGRAM_WEBHOOK_SECRET` | backend | `<32-char-secret>` | Yes | Constant-time verified `X-Telegram-Bot-Api-Secret-Token` header. |
| `NEXT_PUBLIC_API_URL` | frontend-admin, frontend-web | `http://localhost:8000/api/v1` | No | Public API base URL consumed by Next.js frontends. |

<<APP_K>>
| Template Code | Format | Language | Required Sections |
|---|---|---|---|
| `BEO_DAILY` | A4 PDF | EN / KH (`Noto Sans Khmer`) | Branch header, date, room-by-room schedule, seating layout, headcount, catering serve times & dietary highlights, AV checklist. |
| `INVOICE_VAT` | A4 PDF | EN / KH | Company & branch header, customer TIN, itemized room/catering/AV lines, VAT breakdown, dual USD & KHR totals, KHQR payment box. |
| `TABLE_QR_CARD` | A5 / Tent Card PDF | EN / KH | Room name, scannable Table QR (`/[locale]/room/[qr_token]`), 3-icon guide (Wi-Fi, Snacks, Tech Help). |
| `MEETING_BRIEF` | Web + Print PDF | EN / KH | Event title, branch map link, parking instructions, bilingual agenda, host Check-In QR code. |

<<APP_L>>
### L.1 Initial Seed & Legacy Data Migration Strategy

1. **Alembic Baseline & Seed Script:** `backend/app/db/seed.py` idempotently seeds 2 branches (`BCH-PP-01`, `BCH-SR-01`), 1 splittable Grand Ballroom (`Hall A`/`Hall B`), 2 meeting rooms, bilingual catering items, AV equipment, 6 RBAC roles, sample staff accounts and sample bookings.
2. **Legacy Spreadsheet Import:** Existing future bookings and corporate customer rosters are validated via CSV dry-run scripts enforcing split-hall overlap checks and `branch_id` mapping prior to production cutover.

<<APP_M>>
| ID | Open Decision / Assumption | Owner | Target Resolution |
|---|---|---|---|
| OD-01 | Confirm applicable Cambodia VAT rate (10% shown as illustrative example) and whether catering/AV carry distinct tax treatments. | Client Licensed Tax Adviser | Before Phase 2 UAT |
| OD-02 | Confirm acquiring bank for live NBC Bakong KHQR merchant credentials (`BAKONG_MERCHANT_ID`, `BAKONG_API_TOKEN`) and settlement fee schedule. | Finance Director & Acquiring Bank | Before Production Go-Live |
| OD-03 | Confirm default deposit percentage (30% example) and 48h/24h cancellation refund tiers per room category. | Venue Operations Director | Before Phase 1 Sign-Off |
| OD-04 | Confirm Khmer UI translations and formal Khmer subtitle on cover page with native-speaker reviewer. | Client Operations & Marketing | Before Phase 1 Sign-Off |
| OD-05 | Confirm exact Telegram supergroup IDs for Booking, Pantry and IT teams at each branch. | Branch Managers & IT Lead | Before Phase 2 Staging |
