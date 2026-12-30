"""Mermaid diagram sources for EMRS.
Rules: labels A["text"], no ';' in sequence messages, <br/> for line breaks, state names match project.STATUS."""

D = {}

D['context'] = ('System Context Diagram — Single-Brand Multi-Branch EMRS', '''flowchart TB
    HQ["HQ Admin & Finance<br/>(frontend-admin: All Branches)"]
    STAFF["Branch Staff<br/>(Manager, Reception, Kitchen, IT)"]
    GUEST["Event Hosts & Room Guests<br/>(frontend-web, Telegram Mini App, Table QR)"]
    SIGN["Door Tablets & Lobby TVs<br/>(frontend-web signage routes)"]
    EMRS["ICT BMC EMRS Platform<br/>(FastAPI + PostgreSQL + Redis + ARQ)"]
    KHQR["NBC Bakong KHQR<br/>(Sandbox / Production API)"]
    TLG["Telegram Bot API<br/>(Branch Booking, Pantry & IT Groups)"]
    ACCT["External Accounting System<br/>(Daily Balanced Journal CSV/XLSX)"]

    HQ --> EMRS
    STAFF --> EMRS
    GUEST --> EMRS
    SIGN --> EMRS
    EMRS <--> KHQR
    EMRS <--> TLG
    EMRS --> ACCT''')

D['modules'] = ('EMRS 14-Module Architecture Dependency Graph', '''flowchart TB
    subgraph Core["Foundation & Config"]
        IAM["M13 IAM<br/>Auth, RBAC, Branch Scope"]
        ADM["M14 ADM<br/>Rates, Tax, ARQ, Backups"]
        BRN["M02 BRN<br/>Branches, Wi-Fi, Telegram IDs"]
        RMH["M03 RMH<br/>Rooms & Split Halls"]
        CUS["M04 CUS<br/>Hosts & Meeting Briefs"]
    end
    subgraph Ops["Core Venue Operations"]
        BKG["M05 BKG<br/>Bookings, Redis Locks, Ghost Release"]
        CAT["M06 CAT<br/>Snacks, Lead-Time, Pantry Queue"]
        EQP["M07 EQP<br/>AV Pool & 15m IT Checks"]
        SUP["M08 SUP<br/>Table QR Hub & Support Tickets"]
        SIG["M09 SIG<br/>Door Tablets & Lobby TV"]
    end
    subgraph Fin["Billing, Messaging & Insights"]
        BIL["M10 BIL<br/>USD/KHR Invoices & Bakong KHQR"]
        TLG["M11 TLG<br/>Telegram Bot & Mini App"]
        RPT["M12 RPT<br/>BEO, Analytics & Exports"]
        DSH["M01 DSH<br/>Executive & Branch Dashboard"]
    end
    BRN --> RMH
    RMH --> BKG
    CUS --> BKG
    BKG --> CAT
    BKG --> EQP
    BKG --> SUP
    BKG --> SIG
    BKG --> BIL
    CAT --> BIL
    EQP --> BIL
    BKG --> TLG
    CAT --> TLG
    SUP --> TLG
    BIL --> RPT
    BKG --> DSH''')

D['three_tier'] = ('4-Folder Monorepo & Runtime Three-Tier Architecture', '''flowchart TB
    subgraph Clients["Presentation Tier (Next.js App Router, TypeScript, EN/KH)"]
        FA["frontend-admin<br/>HQ & Branch Operations<br/>(Calendar, Pantry, IT Board, Billing)"]
        FW["frontend-web<br/>Public Booking, Telegram Mini App,<br/>Table QR Hub, Door Tablet, Lobby TV"]
    end
    subgraph App["Application Tier (Python 3.12+ FastAPI & ARQ)"]
        API["FastAPI Async API<br/>(/api/v1/ REST + Webhooks + SSE)"]
        SVC["Core Services<br/>booking_lock, ghost_release,<br/>catering_service, it_support_service, wifi_qr"]
        ARQ["ARQ Background Worker<br/>(Ghost-Release 1m, Pantry 30m, IT 15m)"]
    end
    subgraph Data["Data & External Tier"]
        PG[("PostgreSQL 16<br/>66 Normalized Tables<br/>branch_id Scoped")]
        RD[("Redis 7<br/>Distributed Room Locks<br/>ARQ Queue & Rate Limits")]
        EXT["Bakong KHQR & Telegram Bot API"]
    end
    FA --> API
    FW --> API
    API --> SVC
    SVC --> PG
    SVC --> RD
    ARQ --> PG
    ARQ --> RD
    ARQ --> EXT
    SVC --> EXT''')

D['deploy'] = ('Docker Compose Single-Brand Deployment Topology', '''flowchart TB
    ING["Reverse Proxy (Nginx / Caddy)<br/>TLS 1.3 · :443"]
    FA["Container: frontend-admin<br/>Next.js :3001"]
    FW["Container: frontend-web<br/>Next.js :3000"]
    BE["Container: backend<br/>FastAPI Uvicorn :8000"]
    WK["Container: arq-worker<br/>ARQ Scheduler & Alerts"]
    PG[("Container: postgres<br/>PostgreSQL 16 + pg_dump")]
    RD[("Container: redis<br/>Redis 7 AOF")]

    ING -->|"/admin/*"| FA
    ING -->|"/*"| FW
    ING -->|"/api/v1/*"| BE
    FA --> BE
    FW --> BE
    BE --> PG
    BE --> RD
    WK --> PG
    WK --> RD''')

D['auth'] = ('Staff JWT + Branch Scope & Telegram Mini App Authentication Sequence', '''sequenceDiagram
    participant U as Staff / Mini App Guest
    participant FE as Next.js Frontend
    participant API as FastAPI Auth
    participant DB as PostgreSQL

    U->>FE: Submit email & password (or Telegram initData)
    FE->>API: POST /api/v1/auth/login (or /telegram/miniapp/auth)
    API->>DB: Verify Argon2id hash & lockout (or HMAC-SHA256)
    DB-->>API: User record (role, branch_id)
    API-->>FE: Access JWT (15m) + Rotating Refresh Token
    U->>FE: Request branch bookings
    FE->>API: GET /api/v1/bookings (Bearer JWT)
    API->>API: Enforce RBAC permission & branch_id scope
    API->>DB: SELECT ... WHERE branch_id = scope
    DB-->>API: Scoped branch records
    API-->>FE: 200 OK JSON''')

D['posting'] = ('Split-Hall Redis Lock & Booking Transaction Sequence', '''sequenceDiagram
    participant C as Host / Receptionist
    participant API as FastAPI Bookings
    participant RD as Redis Lock
    participant PG as PostgreSQL
    participant TLG as Telegram Bot

    C->>API: POST /api/v1/bookings (Hall A, 08:00-12:00)
    API->>API: Resolve lock set [Hall A, Grand Ballroom] sorted
    API->>RD: SET lock:room:{id} NX EX 10 (for each sorted ID)
    RD-->>API: Locks acquired
    API->>PG: BEGIN TRANSACTION
    API->>PG: Check overlaps on [Hall A, Grand Ballroom] with 30m buffers
    PG-->>API: 0 overlaps found
    API->>PG: Compute USD/KHR fees, INSERT booking + lines + lock_event
    API->>PG: COMMIT
    API->>RD: Release Redis locks
    API->>TLG: Queue booking alert to branch Telegram group
    API-->>C: 201 Created (BKG-2026-0001, $737.00 / 3,021,700 KHR)''')

D['e2e'] = ('WF-01 End-to-End Venue Reservation, Catering & Support Lifecycle', '''flowchart TB
    S1["1. Public / Mini App / Admin Search<br/>(Branch + Capacity + Split-Hall Filter)"]
    S2["2. Redis Lock & Booking Creation<br/>(Room + Catering Pre-Order + AV Add-Ons)"]
    S3["3. Bakong KHQR 30% Deposit<br/>(USD / KHR -> Booking Confirmed)"]
    S4["4. Digital Meeting Brief & Daily BEO<br/>(Map, Parking, Agenda, Check-In QR)"]
    S5["5. ARQ Automated Pre-Event Alerts<br/>(T-30m Pantry Telegram & T-15m IT AV Check)"]
    S6["6. Door Tablet Check-In (or 15m Ghost Release)<br/>(Room Turns Red / Occupied)"]
    S7["7. In-Room Table QR Hub<br/>(Wi-Fi QR, Instant Snacks, 1-Tap Tech Help)"]
    S8["8. Completion, Unified Invoice & Export<br/>(Room Cleaning + USD/KHR Balance + Journal)"]

    S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7 --> S8''')

D['split_hall_lock'] = ('Split-Hall Parent/Child Mutual Exclusion Logic (booking_lock.py)', '''flowchart TB
    REQ["Booking Request<br/>(target_room_id, start, end)"]
    CHK{"Has parent_room_id<br/>or child halls?"}
    PAR["Lock Set = [target, parent_room_id]<br/>(e.g. Hall A + Grand Ballroom)"]
    CHD["Lock Set = [target, all child halls]<br/>(e.g. Grand Ballroom + Hall A + Hall B)"]
    SNG["Lock Set = [target]<br/>(Standalone Meeting Room)"]
    LOCK["Acquire Sorted Redis Locks<br/>(TTL 10s)"]
    OVL{"PostgreSQL Overlap on<br/>effective_block_start..end?"}
    REJ["Log conflict_parent_child<br/>Return HTTP 409 ROOM_CONFLICT_LOCKED"]
    OK["Commit Booking & Release Locks<br/>Return HTTP 201 Created"]

    REQ --> CHK
    CHK -->|"Child Hall"| PAR --> LOCK
    CHK -->|"Parent Hall"| CHD --> LOCK
    CHK -->|"Standalone"| SNG --> LOCK
    LOCK --> OVL
    OVL -->|"Yes"| REJ
    OVL -->|"No"| OK''')

D['ghost_release'] = ('15-Minute Ghost-Release ARQ Worker Flow (ghost_release.py)', '''flowchart TB
    CRON["ARQ Scheduler (Every 1 Minute)"]
    Q["Query Confirmed Bookings where<br/>ghost_release_eligible=true AND checked_in_at IS NULL<br/>AND NOW >= start_time + ghost_release_mins"]
    FND{"Eligible Ghost<br/>Bookings Found?"}
    REL["Update status = auto_released<br/>Set auto_released_at & Log History"]
    FREE["Room Immediately Free on Calendar & Door Tablet"]
    NOTIF["Send Bilingual Telegram Notice<br/>to Host & Branch Booking Group"]
    DONE["Log arq_job_runs (succeeded)"]

    CRON --> Q --> FND
    FND -->|"No"| DONE
    FND -->|"Yes"| REL --> FREE --> NOTIF --> DONE''')

D['ticket_tlg'] = ('1-Tap In-Room Tech Help & Telegram Inline Button Sequence', '''sequenceDiagram
    participant G as Meeting Guest (Table QR)
    participant API as FastAPI Support Service
    participant PG as PostgreSQL
    participant TLG as Branch IT Telegram Group
    participant IT as IT Support Technician

    G->>API: POST /api/v1/public/room/report-issue (No Display)
    API->>PG: INSERT support_tickets (open) + SLA target
    API->>TLG: Send Alert with [Acknowledge] & [Resolved] buttons
    API-->>G: 201 Created (Ticket TKT-2026-0001)
    IT->>TLG: Tap [Acknowledge] inline button
    TLG->>API: POST /api/v1/telegram/webhook (callback_query)
    API->>PG: Verify staff telegram_user_id & update status=in_progress
    API->>TLG: Edit message showing Acknowledged by Technician
    IT->>TLG: Tap [Resolved] after fixing projector
    TLG->>API: POST /api/v1/telegram/webhook (callback_query)
    API->>PG: Update status=resolved & compute SLA compliance
    API->>TLG: Edit message showing Resolved timestamp''')

D['st_booking'] = ('Booking Lifecycle State Diagram (bookings)', '''stateDiagram-v2
    [*] --> pending
    pending --> confirmed : KHQR deposit or staff confirm
    pending --> checked_in : Walk-in check-in
    pending --> cancelled : Cancel / unpaid expiry
    confirmed --> checked_in : Reception or Door Tablet check-in
    confirmed --> auto_released : 15m ghost-release (eligible rooms)
    confirmed --> cancelled : Cancel with reason
    checked_in --> completed : Meeting ended (room -> cleaning)
    completed --> [*]
    cancelled --> [*]
    auto_released --> [*]''')

D['st_catering'] = ('Catering Order State Diagram (booking_catering_orders)', '''stateDiagram-v2
    [*] --> pending
    pending --> preparing : Kitchen starts prep
    pending --> cancelled : Cancelled with reason
    preparing --> delivered : Delivered to room
    preparing --> cancelled : Cancelled with reason
    delivered --> [*]
    cancelled --> [*]''')

D['st_ticket'] = ('In-Room Support Ticket State Diagram (support_tickets)', '''stateDiagram-v2
    [*] --> open
    open --> in_progress : Acknowledge (Admin or Telegram)
    open --> resolved : Instant Telegram resolve
    in_progress --> resolved : Issue fixed
    resolved --> [*]''')

D['st_invoice'] = ('Unified Invoice State Diagram (invoices)', '''stateDiagram-v2
    [*] --> draft
    draft --> unpaid : Issue invoice
    draft --> cancelled : Cancel draft
    unpaid --> partially_paid : Partial payment / deposit
    unpaid --> paid : Full settlement
    unpaid --> overdue : Past due_date
    unpaid --> cancelled : Cancel (no payments)
    partially_paid --> paid : Final balance settled
    partially_paid --> overdue : Past due_date
    overdue --> partially_paid : Partial payment
    overdue --> paid : Full settlement
    paid --> [*]
    cancelled --> [*]''')
