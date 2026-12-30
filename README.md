# Mekong Pavilion Venues — Event, Meeting Room & Hall Reservation System (EMRS)

Single-brand, multi-branch (`branch_id` scoped, PostgreSQL Row-Level Security) venue reservation, split-hall locking, catering/pantry queue, in-room Table QR guest concierge, door/lobby digital signage, and Bakong KHQR billing platform built from `docs/out/srs.md`.

## Architecture
- **`backend/`**: FastAPI + async SQLAlchemy 2.0 + Alembic + PostgreSQL 16 (RLS) + Redis 7 distributed split-hall locks (`booking_lock.py`) + background worker (`ghost_release.py`, 30-min pantry alerts, 15-min IT checks) + MinIO attachment storage + `fpdf2` PDF & `openpyxl` Excel reporting.
- **`frontend-admin/`** (`:3001` / Nginx `:8081`): Staff Operations Console with GMS AppShell, Branch Switcher, Recharts Executive Dashboard, Split-Hall Reservations, Pantry Queue, IT Support Board, Billing & KHQR, 20-Report Explorer + Double-Entry Journal, and 3-View RBAC Matrix.
- **`frontend-web/`** (`:3000` / Nginx `:8080`): Separated Public Booking Portal, Telegram Mini App checkout, In-Room Table QR Hub (`/en/room/qr-pp-hall-a-2026`), Door Display Tablet (`/en/display/room/<id>`), Lobby Signage TV (`/en/display/lobby/<branch_id>`), and Digital Meeting Briefs.
- **`nginx/`**: Dual-port HTTP reverse proxy (`nginx.conf`) + production TLS 1.3 & HSTS blueprint (`nginx.tls.conf`).

## Quick Start (Docker Compose)
```bash
docker compose up -d --build
```

### Live URLs
- **Public Portal & Signage (Nginx):** http://localhost:8080
- **Admin Console (Nginx):** http://localhost:8081/login
- **In-Room Table QR Hub Demo:** http://localhost:8080/en/room/qr-pp-hall-a-2026
- **Backend OpenAPI Docs:** http://localhost:8000/api/docs
- **Health Readiness:** http://localhost:8000/health/ready

## Seeded Demo Accounts (Password: `Admin@12345`)
| Role | Email | Branch Scope |
|---|---|---|
| HQ Admin | `admin@mekongpavilion.com.kh` | All Branches (`ALL` switcher) |
| Branch Manager | `manager.pp@mekongpavilion.com.kh` | Phnom Penh Central (`BCH-PP-01`) |
| Receptionist | `reception.pp@mekongpavilion.com.kh` | Phnom Penh Central (`BCH-PP-01`) |
| Pantry / Kitchen Staff | `pantry.pp@mekongpavilion.com.kh` | Phnom Penh Central (`BCH-PP-01`) |
| IT Support Technician | `it.pp@mekongpavilion.com.kh` | Phnom Penh Central (`BCH-PP-01`) |
| Finance Officer | `finance.pp@mekongpavilion.com.kh` | Phnom Penh Central (`BCH-PP-01`) |

## Local Verification Commands
```bash
# Backend migrations & SRS acceptance tests
cd backend && python -m alembic history && python -m pytest -v

# Frontend TypeScript checks
pnpm --dir frontend-admin exec tsc --noEmit
pnpm --dir frontend-web exec tsc --noEmit
```
