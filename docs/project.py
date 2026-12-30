"""Project configuration for the SRS builder: identity, cover page, module list and generator settings.
ICT BMC Event, Meeting Room & Hall Reservation System (EMRS)."""

# ---------------- identity and cover
SYSTEM_NAME = 'Event, Meeting Room & Hall Reservation System'
ACRONYM = 'EMRS'
ORG = 'ICT BMC'
DOC_ID = 'ICTBMC-EMRS-SRS-2026-001'
DOC_DATE = '30 December 2026'
AUTHOR = 'ICT BMC Enterprise Software Engineering Division'
KEYWORDS = 'EMRS, Event Reservation, Meeting Room, Hall Booking, Catering, Bakong KHQR, Telegram Bot, SRS, ISO/IEC/IEEE 29148, Cambodia'
HEADER_TEXT = 'ICT BMC | Event, Meeting Room & Hall Reservation System (EMRS) — Software Requirements Specification'
FOOTER_PREFIX = 'Confidential — Property of ICT BMC (Cambodia) | Doc ID: ICTBMC-EMRS-SRS-2026-001 | Page '
COVER_BANNER = 'ICT BMC — ENTERPRISE SOFTWARE ENGINEERING DIVISION'
COVER_TITLE = 'Event, Meeting Room & Hall Reservation System (EMRS)'
COVER_SUBTITLE_LOCAL = 'ប្រព័ន្ធកក់បន្ទប់ប្រជុំ សាលសន្និសីទ សេវាអាហារសម្រន់ និងជំនួយបច្ចេកទេសឌីជីថល'
COVER_TAGLINE = ('Single-Brand, Multi-Branch Venue Reservation, Split-Hall Scheduling, Integrated Snacks & Catering, '
                 'In-Room Table QR Hub, Digital Device Support, Door/Lobby Signage, Bakong KHQR Payments and Telegram Bot Operations for Cambodia.')
COVER_META = [
    ('Document Identifier', DOC_ID),
    ('Project Name', SYSTEM_NAME),
    ('Acronym', ACRONYM),
    ('Developing Organization', 'ICT BMC'),
    ('Division', 'Enterprise Software Engineering Division'),
    ('Architecture Scope', 'Single-Brand, Multi-Branch (branch_id scoping; no multi-tenant SaaS)'),
    ('Target Market', 'Multi-branch conference centres, business hubs, coworking venues and hotels in Cambodia'),
    ('Target Users', 'HQ Admins, Branch Managers, Receptionists, Kitchen/Pantry Staff, IT Support, Finance Officers and Event Hosts/Guests'),
    ('System Type', 'Enterprise Monorepo Web Platform (FastAPI + Next.js Admin & Public/Signage Portals + Telegram Mini App)'),
    ('Document Version', 'Version 1.0'),
    ('Document Status', 'Draft for Stakeholder Review'),
    ('Document Date', DOC_DATE),
    ('Standard', 'ISO/IEC/IEEE 29148:2018'),
    ('Languages', 'English (EN) and Khmer (KH) with Noto Sans Khmer'),
    ('Currencies', 'USD base pricing and KHR dual display/payment with per-branch exchange_rate_override'),
    ('Time Zone', 'Asia/Phnom_Penh (UTC+07:00)'),
    ('Deployment', 'Docker Compose (Single-Brand Cloud or On-Premises)'),
    ('Approval', 'Pending Approval (see Section 2.2)'),
    ('Classification', 'CONFIDENTIAL — For Authorized Engineering, Executive and Client Stakeholders Only'),
]
COVER_NOTE = ('This document is a draft for stakeholder review prepared by the ICT BMC Enterprise Software Engineering Division. '
              'No stakeholder interviews, approvals, compliance reviews or historical revisions are claimed. '
              'Regulatory values such as VAT (10% illustrative example) and Bakong KHQR settlement parameters are configuration examples '
              'that require confirmation by the venue operator\'s licensed Cambodian tax adviser and acquiring bank (Section 9.2, Appendix M). '
              'The Khmer subtitle is a proposed translation for native-speaker review.')

# ---------------- modules: (id, code, name, capabilities, depends on, phase 1-5, optional?)
MODULES = [
    ('M01', 'DSH', 'Executive & Branch Dashboard',
     'Branch-scoped KPI cards, HQ All-Branches switcher, occupancy and revenue charts, live room grid, pantry/IT alerts',
     'BKG, CAT, SUP, BIL, RMH', 2, False),
    ('M02', 'BRN', 'Branch & Facility Configuration',
     'Branch directory, bilingual addresses, map and parking info, Wi-Fi SSID/password, exchange_rate_override, Telegram group IDs, holidays',
     'ADM, IAM', 1, False),
    ('M03', 'RMH', 'Rooms, Split Halls & Amenities',
     'Rooms and halls master, parent/child split-hall hierarchy, setup/teardown buffers, slot pricing, amenities JSON, status and QR tokens',
     'BRN, ADM', 1, False),
    ('M04', 'CUS', 'Customer & Host Directory',
     'Corporate and individual hosts, contacts, Telegram user linking, VIP/corporate discounts, booking history, digital meeting briefs, feedback',
     'ADM', 1, False),
    ('M05', 'BKG', 'Room & Hall Reservations',
     'Availability search, Redis distributed lock and split-hall mutual exclusion, slot bookings, check-in, 15-min ghost auto-release, reschedule, BEO',
     'BRN, RMH, CUS, CAT, EQP, BIL, TLG', 1, False),
    ('M06', 'CAT', 'Snacks, Coffee Breaks & Catering',
     'Bilingual menu, lead_time_mins enforcement, pre-order and Table QR snack orders, pantry prep queue, 30-min Telegram pantry alerts, dietary notes',
     'BRN, BKG, RMH, TLG', 2, False),
    ('M07', 'EQP', 'AV & Digital Equipment Management',
     'Fixed and portable AV/adapter/video-conf inventory, booking add-ons, stock availability checks, 15-min IT tech-check alerts, maintenance logs',
     'BRN, RMH, BKG, TLG', 2, False),
    ('M08', 'SUP', 'In-Room Table QR Hub & IT Support',
     'Table QR hub (Info & Wi-Fi QR payload, Order Snacks, 1-tap Tech Help), live support ticket board, instant Telegram IT pings with inline buttons, SLA tracking',
     'BRN, RMH, BKG, CAT, TLG', 2, False),
    ('M09', 'SIG', 'Door Tablets & Lobby Digital Signage',
     'Live Green/Red room door tablet display with check-in and Wi-Fi QR, TV-ready lobby schedule board, signage device registry and heartbeats',
     'BRN, RMH, BKG', 3, False),
    ('M10', 'BIL', 'Billing, KHQR Payments & Invoicing',
     'Unified room/catering/equipment invoices in USD and KHR, Bakong KHQR adapter (sandbox and production), deposits, partial payments, refunds, accounting export',
     'BKG, CAT, EQP, ADM', 2, False),
    ('M11', 'TLG', 'Telegram Bot, Mini App & Notifications',
     'Telegram webhook, branch booking/pantry/IT group alerts, inline Acknowledge/Resolved callbacks, Telegram Mini App booking auth, templates and delivery logs',
     'BRN, BKG, CAT, SUP, IAM', 2, False),
    ('M12', 'RPT', 'Reports, BEO & Analytics',
     'Room utilization, split-hall revenue, catering and pantry summaries, IT support SLA analytics, daily BEO/setup sheets (PDF/XLSX), financial reconciliation',
     'All transactional modules', 3, False),
    ('M13', 'IAM', 'Identity, Access & Audit',
     'JWT authentication, refresh tokens, MFA, staff users (hq_admin, branch_manager, receptionist, kitchen, it_support, finance_officer), branch scoping, audit logs',
     'BRN, ADM', 1, False),
    ('M14', 'ADM', 'System Administration & Integrations',
     'Global exchange rate, tax codes, numbering sequences, payment methods, KHQR/Telegram settings, ARQ background job logs, backups, health checks',
     'IAM', 1, False),
]

# ---------------- database: document line tables -> header table; status transitions per document table (Appendix H)
LINE_PARENT = {
    'booking_attendees': 'bookings',
    'booking_catering_items': 'booking_catering_orders',
    'booking_equipment': 'bookings',
    'invoice_items': 'invoices',
}
STATUS = {
    'bookings': 'pending → confirmed → checked_in → completed; pending/confirmed → cancelled; confirmed → auto_released (15-min ghost release); pending → checked_in (walk-in)',
    'room_maintenance_blocks': 'scheduled → in_progress → completed; scheduled → cancelled',
    'beo_documents': 'draft → finalized → distributed; finalized → revised',
    'booking_catering_orders': 'pending → preparing → delivered; pending/preparing → cancelled',
    'equipment_checklists': 'pending → verified → issue_flagged; issue_flagged → verified',
    'support_tickets': 'open → in_progress → resolved; open → resolved (instant Telegram resolve)',
    'invoices': 'draft → unpaid → partially_paid → paid; unpaid → paid; unpaid/partially_paid → overdue → partially_paid | paid; draft/unpaid → cancelled',
    'payments': 'posted → voided',
    'khqr_transactions': 'pending → paid; pending → expired; pending → cancelled',
    'refunds': 'draft → approved → posted; draft/approved → cancelled',
    'accounting_export_batches': 'draft → exported → locked; locked → reopened',
}
# state diagrams drawn in Appendix H: (diagrams.D key, document table); every state used must appear in STATUS
STATE_DIAGRAMS = [
    ('st_booking', 'bookings'),
    ('st_catering', 'booking_catering_orders'),
    ('st_ticket', 'support_tickets'),
    ('st_invoice', 'invoices'),
]
STDCOLS = {
    'global': 'id (UUID PK), created_at, updated_at',
    'tenant': 'id (UUID PK), created_at/by, updated_at/by, row_version (single-brand scope; no tenant_id)',
    'master': 'id (UUID PK), created_at/by, updated_at/by, row_version',
    'config': 'id (UUID PK), created_at/by, updated_at/by, row_version',
    'doc': 'id (UUID PK), branch_id (FK→branches, IDX), doc_no (UQ), status (CHECK per Appendix H), notes, created_at/by, updated_at/by, row_version; IDX(branch_id, status, created_at)',
    'line': 'id (UUID PK), parent_id (FK→{parent} ON DELETE CASCADE while draft/pending), line_no; UQ(parent_id, line_no), created_at/by, updated_at/by, row_version',
    'ledger': 'id (UUID PK), branch_id (FK→branches where branch-scoped), created_at, created_by — append-only, no update columns',
    'link': 'id (UUID PK), created_at, created_by',
}
DATA_DICT_NOTE = ('All 66 tables belong to a single brand with branch_id scoping on every operational table (no tenant_id and no multi-tenant SaaS constructs). '
                  'All tables are in third normal form except deliberate, documented header totals on bookings, booking_catering_orders and invoices, '
                  'which are recalculated transactionally on the backend from their line items and verified by reconciliation jobs.')

# ---------------- ERDs: (area title, space-separated tables); every table must appear in at least one group
ERD_GROUPS = [
    ('Identity, access and branch administration',
     'branches branch_holidays branch_operating_overrides branch_wifi_rotations users roles permissions role_permissions user_roles user_sessions refresh_tokens audit_logs'),
    ('Rooms, split halls and pricing',
     'branches rooms room_layouts room_photos room_status_logs room_maintenance_blocks room_pricing_rules'),
    ('Customers, bookings and split-hall locking',
     'branches rooms room_layouts customers customer_contacts bookings booking_attendees booking_lock_events booking_status_history booking_reschedules digital_meeting_briefs customer_feedback beo_documents'),
    ('Snacks, coffee breaks and catering',
     'branches rooms bookings catering_items catering_packages catering_package_items booking_catering_orders booking_catering_items pantry_prep_logs'),
    ('AV equipment and IT support tickets',
     'branches rooms bookings users equipment_items room_fixed_equipment booking_equipment equipment_checklists equipment_maintenance_logs support_tickets support_ticket_events wifi_qr_scans sla_policies'),
    ('Door tablets and lobby digital signage',
     'branches rooms bookings signage_devices signage_announcements signage_heartbeats'),
    ('Billing, Bakong KHQR payments and exports',
     'branches bookings customers invoices invoice_items payments khqr_transactions refunds payment_methods tax_codes currencies exchange_rates accounting_export_batches'),
    ('Telegram bot, notifications, reports and system jobs',
     'branches users telegram_webhook_events notification_templates notifications notification_deliveries report_runs document_templates system_settings numbering_sequences arq_job_runs backup_runs'),
]
CORE = ('branches rooms customers bookings booking_catering_orders booking_catering_items catering_items '
        'equipment_items booking_equipment support_tickets invoices payments khqr_transactions signage_devices users')

# ---------------- API generation settings (keys are module.resource.action, lower-case module code)
PUBLIC = {
    'iam.auth.login': '',
    'iam.auth.refresh': '',
    'iam.auth.password_forgot': '',
    'iam.auth.password_reset': '',
    'iam.auth.mfa_verify': 'MFA challenge token',
    'adm.health.live': '',
    'adm.health.ready': '',
    'bkg.public_booking.availability': 'Public booking portal & Telegram Mini App',
    'bkg.public_booking.create': 'Public booking portal & Telegram Mini App',
    'cus.briefs.view': 'Signed meeting brief token',
    'sup.table_hub.info': 'Room qr_token',
    'sup.table_hub.wifi_qr': 'Room qr_token',
    'sup.table_hub.snack_menu': 'Room qr_token',
    'sup.table_hub.order_snacks': 'Room qr_token',
    'sup.table_hub.report_issue': 'Room qr_token',
    'sig.door.status': 'Paired signage device token',
    'sig.door.checkin': 'Paired signage device token + checkin_token',
    'sig.lobby.schedule': 'Paired lobby signage token',
    'tlg.webhook.receive': 'Telegram X-Telegram-Bot-Api-Secret-Token header',
    'tlg.miniapp.auth': 'Telegram WebApp initData HMAC-SHA256',
    'bil.khqr.callback': 'Bakong KHQR signed webhook or sandbox trigger',
}
AUTHONLY = [
    'iam.auth.me', 'iam.auth.switch_branch', 'iam.auth.logout',
    'iam.mfa.enrol', 'iam.mfa.verify',
    'tlg.notifications.list', 'tlg.notifications.read', 'tlg.notifications.readall',
]
IDEM_ACTIONS = [
    'create', 'confirm', 'checkin', 'complete', 'post', 'pay', 'generate_khqr',
    'order_snacks', 'report_issue', 'deliver', 'acknowledge', 'resolve',
    'generate_beo', 'export_batch', 'refund_post',
]
REASON_ACTIONS = ['cancel', 'void', 'reject', 'reopen', 'deactivate', 'revoke', 'auto_release']
JOB_ACTIONS = ['run', 'generate_beo', 'export_batch', 'trigger_backup']
EXTRA_ACTION_ERRORS = {
    'ROOM_CONFLICT_LOCKED': ['create', 'reschedule', 'confirm'],
    'LEAD_TIME_VIOLATION': ['create', 'order_snacks'],
    'INSUFFICIENT_EQUIPMENT': ['create', 'add_equipment'],
}
PERM_EXAMPLES = ['bkg.bookings:C', 'bkg.bookings:P', 'cat.orders:P', 'sup.tickets:P', 'bil.payments:X', 'brn.branches:U', 'iam.roles:U']
PERMISSION_INTRO = (
    'Permissions are granted per module resource using the letters V View, C Create, U Update, D Delete permitted draft records, '
    'A Approve, J Reject, P Process (confirm, check-in, prepare, deliver, acknowledge, resolve, post), R Reverse/Reopen, X Cancel or void, '
    'E Export or print, M Manage (configure, pair devices, rotate QR/Wi-Fi). Every operational query is additionally scoped by `branch_id`: '
    '`hq_admin` users may switch between All Branches or a specific branch, whereas `branch_manager`, `receptionist`, `kitchen`, `it_support` '
    'and `finance_officer` users are strictly restricted to their assigned `branch_id` (Section 16.3).'
)

# ---------------- narrative hooks
TXN_NOTE = '**Split-hall booking lock and reservation transaction flow.** Every booking creation or reschedule acquires Redis distributed locks for the target room plus its parent or child halls before verifying PostgreSQL overlap constraints (Section 10.4).'
WF_IMPACT_LABEL = 'Operational, financial and Telegram notification impact'
EXTRA_WF_FIGS = {'WF-03': ['split_hall_lock']}
UI_INTRO = (
    'The platform delivers two separated Next.js (App Router, TypeScript) frontends styled with Tailwind CSS, shadcn/ui, Lucide icons, '
    'React Hook Form with Zod, TanStack Table and Recharts: `frontend-admin` for HQ and branch operations, and `frontend-web` for the public '
    'booking portal, Telegram Mini App, In-Room Table QR Hub, Door Display Tablet and Lobby Digital Signage. Both frontends support English (EN) '
    'and Khmer (KH) via `[locale]` routing (`next-intl` + `Noto Sans Khmer`).'
)
WIRES = [
    ('login', 'Staff login (UI-AUT-01)'),
    ('dashboard', 'HQ and branch dashboard with Branch Switcher (UI-DSH-01)'),
    ('calendar', 'Visual calendar and split-hall grid (UI-BKG-01)'),
    ('booking_detail', 'Booking detail, catering, equipment and KHQR (UI-BKG-02)'),
    ('pantry_queue', 'Live pantry and catering prep queue (UI-CAT-02)'),
    ('it_board', 'IT support ticket board and 15-min AV checks (UI-SUP-01)'),
    ('public_book', 'Public booking and Telegram Mini App wizard (UI-BKG-05)'),
    ('table_qr_hub', 'In-Room Table QR Hub: Wi-Fi QR, Snacks, Tech Help (UI-SUP-03)'),
    ('door_tablet', 'Room door display tablet: Green/Red status and check-in (UI-SIG-01)'),
    ('lobby_signage', 'TV-ready lobby signage schedule board (UI-SIG-02)'),
    ('invoice_khqr', 'Unified USD/KHR invoice and Bakong KHQR payment (UI-BIL-01)'),
    ('beo_reports', 'Reports and downloadable daily BEO setup sheet (UI-RPT-01)'),
    ('branch_settings', 'Branch config: Wi-Fi, exchange rate and Telegram groups (UI-BRN-01)'),
    ('roles', 'Staff users, branch scoping and RBAC matrix (UI-IAM-02)'),
]

# ---------------- Appendix F (posting.py examples)
POSTING_LABEL = 'accounting export examples'
APPF_TITLE = 'Accounting Export Mapping and Debit/Credit Examples'
APPF_INTRO = (
    'EMRS is an operational venue reservation and hospitality platform and does not maintain a full general ledger. '
    'It generates a daily, branch-scoped balanced journal summary (CSV/XLSX or JSON API, Section 21) for import into the company\'s '
    'accounting software. The mapping below uses a sample chart of accounts (configurable in Settings) and illustrative amounts in USD '
    'matching our Phnom Penh Central sample booking (`BKG-2026-0001`); every example is verified programmatically to balance.'
)
APPF_COA_LABEL = 'Sample account mapping'
APPF_CONTROLS = (
    '**Export controls.** Each exported journal line carries `branch_id`, source type, source ID and event code so the external accounting system '
    'rejects duplicates; an export batch is generated only when total debits equal total credits; exported dates are locked against re-export '
    'unless an HQ Admin or Finance Officer re-opens the batch with an audited reason; adjustments and refunds export as reversing entries on the adjustment date.'
)
