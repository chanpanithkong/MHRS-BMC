"""UI screen inventory (Section 14) for both frontend-admin and frontend-web."""
S = []
def scr(sid, mod, menu, route, purpose, layout, actions, apis):
    S.append(dict(id=sid, mod=mod, menu=menu, route=route, purpose=purpose, layout=layout, actions=actions, apis=apis.split(',')))

# ---------------- Authentication (Admin)
scr('UI-AUT-01', 'IAM', 'Auth › Staff Login', '/[locale]/login',
    'Authenticate HQ Admin and branch staff with email/password, optional TOTP MFA and EN/KH toggle.',
    'Centered login card with language switcher, password reveal and conditional 6-digit MFA step.',
    'Sign in, Forgot password, Verify MFA, Toggle EN/KH.',
    'iam.auth.login,iam.auth.mfa_verify,iam.auth.password_forgot,iam.auth.password_reset')

# ---------------- M01 Dashboard (Admin)
scr('UI-DSH-01', 'DSH', 'Dashboard › Overview', '/[locale]/dashboard',
    'Branch-scoped or All-Branches executive overview with live KPIs, occupancy, revenue and upcoming operational alerts.',
    'Top navbar with Branch Switcher, 6 KPI cards, 2 Recharts charts (revenue + slot occupancy), live room board and 60-min alerts feed.',
    'Switch branch, Filter date range, Jump to pantry/IT alerts, Export summary.',
    'dsh.overview,iam.auth.switch_branch')

# ---------------- M02 Branches (Admin)
scr('UI-BRN-01', 'BRN', 'Branches › Branch Directory', '/[locale]/branches',
    'Manage venue branches, bilingual addresses, map links, parking instructions, Wi-Fi credentials, exchange_rate_override and Telegram group IDs.',
    'Branch list cards with active status, effective KHR rate badge and slide-over editor.',
    'Create branch, Edit branch, Rotate Wi-Fi, Test Telegram groups, Deactivate.',
    'brn.branches,brn.wifi_logs')
scr('UI-BRN-02', 'BRN', 'Branches › Holidays & Hours', '/[locale]/branches/holidays',
    'Configure branch holiday blackouts (e.g. Khmer New Year) and date-specific operating hour overrides.',
    'Split view: Holiday calendar table on left, Special Operating Hours override table on right.',
    'Add holiday, Toggle is_closed, Add operating override, Delete.',
    'brn.holidays,brn.overrides')

# ---------------- M03 Rooms & Split Halls (Admin)
scr('UI-RMH-01', 'RMH', 'Rooms & Halls › Room Directory', '/[locale]/rooms',
    'Manage rooms and splittable parent/child halls, capacities, USD slot rates, buffers, amenities JSON and live status.',
    'Grouped hierarchy tree showing Grand Ballroom -> Hall A/B plus standalone meeting rooms, status badges and rate columns.',
    'Create room, Edit hierarchy, Set status, Rotate Table QR, Download Table QR card.',
    'rmh.rooms,rmh.status_logs')
scr('UI-RMH-02', 'RMH', 'Rooms & Halls › Layouts & Photos', '/[locale]/rooms/[id]/config',
    'Configure seating layouts (boardroom/theater/banquet), gallery photos and peak/weekend pricing rules.',
    'Tabbed detail view: Seating Layouts, Gallery Photos, Fixed Equipment, Pricing Rules.',
    'Add layout, Upload photo, Reorder gallery, Add pricing rule.',
    'rmh.layouts,rmh.photos,rmh.pricing_rules,eqp.fixed')
scr('UI-RMH-03', 'RMH', 'Rooms & Halls › Maintenance Blocks', '/[locale]/rooms/maintenance',
    'Schedule and track room cleaning or maintenance blocks that automatically lock parent/child halls.',
    'Filterable table + mini timeline with Start, Complete and Cancel actions.',
    'Create block, Start maintenance, Complete, Cancel.',
    'rmh.maintenance')

# ---------------- M04 Customers (Admin + Public Brief)
scr('UI-CUS-01', 'CUS', 'Customers › Host Directory', '/[locale]/customers',
    'Search and manage corporate/individual hosts, Telegram links, VIP flags and corporate discounts.',
    'Searchable TanStack Table with VIP badges, Telegram linked status and quick-create drawer.',
    'Create host, Edit discount, Link Telegram, Deactivate.',
    'cus.customers')
scr('UI-CUS-02', 'CUS', 'Customers › Host Profile', '/[locale]/customers/[id]',
    'View host contacts, booking history, dual-currency billing statement and post-event feedback.',
    'Header summary card + tabs (Bookings, Contacts, Statement, Feedback).',
    'Add contact, Export statement, Start new booking.',
    'cus.customers.get,cus.customers.bookings,cus.customers.statement,cus.contacts,cus.feedback')
scr('UI-CUS-03', 'CUS', 'Public Web › Digital Meeting Brief', '/[locale]/brief/[share_token]',
    'Shareable attendee page with bilingual agenda, Google Maps pin, parking instructions, room info and QR check-in.',
    'Clean mobile-friendly card layout with Add-to-Calendar button, Map link and Check-In QR.',
    'Open map, Copy agenda, Display Check-In QR.',
    'cus.briefs')

# ---------------- M05 Bookings & Split-Hall Calendar (Admin + Public Web)
scr('UI-BKG-01', 'BKG', 'Bookings › Visual Calendar & Split-Hall Grid', '/[locale]/bookings/calendar',
    'Color-coded Morning/Afternoon/Evening/Full-Day timeline displaying parent/child split-hall locks and maintenance blocks.',
    'Horizontal room timeline grouped by parent/child halls with hatched lock overlays and quick-book modal.',
    'Filter date/branch, Create booking, Drag/reschedule, Inspect lock events.',
    'bkg.bookings.calendar,bkg.bookings.split_hall_grid,bkg.bookings.availability,bkg.lock_events')
scr('UI-BKG-02', 'BKG', 'Bookings › Booking Detail & Lifecycle', '/[locale]/bookings/[id]',
    'Manage booking details, room/catering/equipment totals in USD & KHR, attendees, check-in QR, KHQR status and lifecycle actions.',
    'Header with status pill and action bar + tabs (Overview, Catering Orders, Equipment, Attendees, History, Invoice).',
    'Confirm, Check In, Reschedule, Complete, Cancel, Generate BEO, Publish Meeting Brief.',
    'bkg.bookings,bkg.attendees,bkg.status_history,bkg.reschedules')
scr('UI-BKG-03', 'BKG', 'Bookings › Bookings List', '/[locale]/bookings',
    'Filterable operational register of all bookings with payment status, deposit badges and ghost-release indicators.',
    'Filter bar (status, slot_type, payment_status, date range) + TanStack Table.',
    'Search, Filter, Export, Open detail.',
    'bkg.bookings.list')
scr('UI-BKG-04', 'BKG', 'Bookings › Daily BEO & Setup Sheets', '/[locale]/bookings/beo',
    'Generate, finalize, distribute and download Banquet Event Orders (BEO) and daily branch setup sheets.',
    'Date picker + list of versioned BEO snapshots with preview pane and PDF download.',
    'Generate BEO, Finalize, Distribute to staff, Download PDF.',
    'bkg.beo')
scr('UI-BKG-05', 'BKG', 'Public Web › Public Booking & Telegram Mini App', '/[locale]/book',
    '5-step guest booking wizard: Branch -> Capacity/Equipment Filter -> Slot -> Snacks & AV Add-ons -> Bakong KHQR Deposit & Meeting Brief.',
    'Responsive stepper UI optimized for desktop browser and Telegram Mini App WebView with live USD/KHR summary.',
    'Select branch, Filter rooms, Pick slot, Add catering/AV, Pay Bakong KHQR, Share Meeting Brief.',
    'bkg.public_booking,tlg.miniapp.auth,bil.khqr.generate_khqr,bil.khqr.status')

# ---------------- M06 Snacks & Catering (Admin)
scr('UI-CAT-01', 'CAT', 'Catering › Menu & Packages', '/[locale]/catering/menu',
    'Manage bilingual catering items, USD pricing, units, min_qty, lead_time_mins, Table QR eligibility and packages.',
    'Category filter tabs (Coffee Break, Snack, Drink, Lunch Box, Packages) + availability switches.',
    'Create item, Edit lead time, Toggle live availability, Manage packages.',
    'cat.items,cat.packages')
scr('UI-CAT-02', 'CAT', 'Catering › Live Pantry Prep Queue', '/[locale]/catering/pantry',
    'Real-time kitchen prep board sorted by serve_time highlighting Pre-Order vs. Table QR badges and dietary notes.',
    '3-column or chronological queue cards (Pending, Preparing, Delivered) with countdown timers and dietary alerts.',
    'Mark Preparing, Mark Delivered, Resend Telegram Pantry Alert, Cancel.',
    'cat.orders,cat.order_items,cat.prep_logs')

# ---------------- M07 Equipment (Admin)
scr('UI-EQP-01', 'EQP', 'Equipment › AV & Device Inventory', '/[locale]/equipment',
    'Manage branch fixed and portable AV/adapter/video-conf inventory, hourly fees, pool quantities and maintenance logs.',
    'Inventory table with total_qty vs. available pool badge + maintenance drawer.',
    'Create item, Check slot availability, Log fault, Resolve maintenance.',
    'eqp.items,eqp.booking_equipment,eqp.maintenance_logs')
scr('UI-EQP-02', 'EQP', 'Equipment › 15-Min IT Pre-Meeting Checklists', '/[locale]/equipment/checklists',
    'Live queue of upcoming meetings requiring 15-minute AV/video-conf readiness checks.',
    'Chronological checklist cards showing room, start countdown, required hardware and verification toggles.',
    'Verify checklist, Flag issue (auto-creates ticket).',
    'eqp.checklists')

# ---------------- M08 In-Room Table QR Hub & IT Support (Admin + Public Web)
scr('UI-SUP-01', 'SUP', 'IT Support › Live Ticket Board', '/[locale]/support/tickets',
    'Real-time queue of in-room AV, Wi-Fi, adapter, AC/light and catering tickets with SLA countdowns and one-click resolve.',
    'Kanban/list toggle (Open, In Progress, Resolved) with SLA breach badges, Telegram sync indicator and event timeline.',
    'Acknowledge, Assign technician, Resolve, View SLA summary.',
    'sup.tickets,sup.ticket_events')
scr('UI-SUP-02', 'SUP', 'IT Support › SLA Policies & QR Analytics', '/[locale]/support/sla',
    'Configure acknowledge/resolve/escalation SLA targets per issue type and inspect Table QR scan engagement.',
    'Editable SLA policy table + Table QR tab usage breakdown chart.',
    'Update SLA policy, Inspect QR scan stats.',
    'sup.sla_policies,sup.wifi_scans')
scr('UI-SUP-03', 'SUP', 'Public Web › In-Room Table QR Hub', '/[locale]/room/[qr_token]',
    'Single-scan mobile guest hub with 3 instant tabs: (1) Info & Wi-Fi QR, (2) Order Snacks, (3) 1-Tap Tech Help.',
    'Mobile-first 3-tab interface in EN/KH with scannable WIFI QR card, instant snack cart and 5 large 1-tap issue tiles.',
    'Scan Wi-Fi QR, Submit instant snack order, Tap No Display / Audio / Adapter / Wi-Fi / AC-Light.',
    'sup.table_hub')

# ---------------- M09 Door Tablets & Lobby Signage (Public Web + Admin)
scr('UI-SIG-01', 'SIG', 'Signage › Room Door Display Tablet', '/[locale]/display/room/[id]',
    'Full-screen kiosk display showing Green (Available), Red (In Meeting) or Amber (Cleaning) status, check-in button and Wi-Fi QR.',
    'High-contrast landscape tablet layout with color-coded header, current/next slot, Check-In modal and corner Wi-Fi QR.',
    'Tap Check In (with checkin_token), View upcoming schedule.',
    'sig.door')
scr('UI-SIG-02', 'SIG', 'Signage › Lobby Schedule TV Board', '/[locale]/display/lobby/[branch_id]',
    'Clean 16:9 TV-ready lobby board displaying today\'s schedule across all branch rooms, floor directions and bilingual announcements.',
    'Full-bleed dark/light high-legibility TV grid with live clock (Asia/Phnom_Penh) and scrolling welcome ticker.',
    'Auto-refresh every 15s (read-only TV kiosk).',
    'sig.lobby')
scr('UI-SIG-03', 'SIG', 'Signage › Device Fleet & Announcements', '/[locale]/signage/devices',
    'Register and monitor door tablets and lobby TVs, check online/offline heartbeats and schedule lobby welcome banners.',
    'Device status cards with battery/heartbeat timestamps + bilingual announcements manager.',
    'Pair device, Rotate token, Schedule announcement.',
    'sig.devices,sig.announcements,sig.heartbeats')

# ---------------- M10 Billing & KHQR (Admin)
scr('UI-BIL-01', 'BIL', 'Billing › Invoices & Bakong KHQR', '/[locale]/billing/invoices',
    'Create, issue and print unified dual-currency USD/KHR invoices, generate Bakong KHQR codes and collect cash/bank payments.',
    'Invoice table + detail view displaying itemized room/catering/AV lines, KHQR modal (with Sandbox Pay button) and payment history.',
    'Issue invoice, Generate KHQR, Simulate Sandbox KHQR, Record payment, Void payment, Print PDF.',
    'bil.invoices,bil.invoice_items,bil.payments,bil.khqr')
scr('UI-BIL-02', 'BIL', 'Billing › Refunds & Accounting Exports', '/[locale]/billing/exports',
    'Manage tiered cancellation refunds (two-person approval) and generate daily balanced accounting journal export batches.',
    'Two tabs: Refunds Approval Queue and Daily Accounting Exports with debit=credit balance badge.',
    'Create refund, Approve/Reject refund, Post refund, Generate export batch, Lock/Reopen batch, Download CSV/XLSX.',
    'bil.refunds,bil.exports,bil.payment_methods')

# ---------------- M11 Telegram & Notifications (Admin)
scr('UI-TLG-01', 'TLG', 'Notifications › Telegram Bot & Templates', '/[locale]/notifications/telegram',
    'Manage bilingual EN/KH notification templates, monitor outbound Telegram delivery logs and inspect webhook events.',
    'Tabs: Bilingual Templates, Delivery Logs (with Retry button), Inbound Webhook Events, In-App Inbox.',
    'Edit template, Retry failed delivery, Inspect webhook callback.',
    'tlg.templates,tlg.deliveries,tlg.webhook_events,tlg.notifications')

# ---------------- M12 Reports (Admin)
scr('UI-RPT-01', 'RPT', 'Reports › Analytics & Exports', '/[locale]/reports',
    'Run and download branch-scoped operational, utilization, catering, IT SLA and financial reports in PDF/XLSX/CSV.',
    'Report catalog grid with parameter drawer (branch, date range, currency) and recent export history table.',
    'Run report, Download PDF/XLSX, Manage printable templates.',
    'rpt.reports,rpt.doc_templates')

# ---------------- M13 IAM (Admin)
scr('UI-IAM-01', 'IAM', 'Access › Staff Users & Sessions', '/[locale]/iam/users',
    'Provision staff accounts across hq_admin, branch_manager, receptionist, kitchen, it_support and finance_officer with branch scoping.',
    'User table with role badge, assigned branch column, Telegram linked indicator and active sessions modal.',
    'Create user, Assign branch, Reset password, Deactivate, Revoke sessions, Enrol MFA.',
    'iam.users,iam.sessions,iam.mfa,iam.auth.me,iam.auth.logout')
scr('UI-IAM-02', 'IAM', 'Access › Roles & Audit Log', '/[locale]/iam/roles',
    'Configure RBAC role-permission matrix and search/export immutable audit logs.',
    'Two tabs: Interactive Permission Matrix (Module x Action Letters) and Filterable Audit Log viewer.',
    'Create role, Toggle permissions, Filter audit log, Export CSV.',
    'iam.roles,iam.permissions,iam.audit')

# ---------------- M14 System Administration (Admin)
scr('UI-ADM-01', 'ADM', 'Settings › System Configuration', '/[locale]/settings',
    'Configure brand settings, global USD-to-KHR exchange rates, tax codes (VAT), document numbering, ARQ jobs and backups.',
    'Settings sidebar tabs: Brand & KHQR Mode, Currencies & Exchange Rates, Tax Codes, Numbering, ARQ Worker Jobs, Backups & Health.',
    'Update setting, Add exchange rate, Edit tax code, Run ghost sweep, Trigger backup, Check health.',
    'adm.settings,adm.currencies,adm.exchange_rates,adm.tax_codes,adm.sequences,adm.arq_jobs,adm.backups,adm.health')
