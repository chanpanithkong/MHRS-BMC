"""API resource registry, roles and RBAC permission matrix for EMRS."""

R = []
def res(mod, key, path, table, crud='LCRUD', acts=(), cacts=(), gets=(), igets=(), name=None, idem=False):
    R.append(dict(mod=mod, key=key, path=path, table=table, crud=crud,
                  acts=tuple(acts), cacts=tuple(cacts), gets=tuple(gets), igets=tuple(igets),
                  name=name or key.replace('_', ' '), idem=idem))

# ---------------- M01 DSH: Executive & Branch Dashboard
res('DSH', 'overview', 'dashboard', 'bookings', crud='',
    gets=('kpis', 'occupancy', 'revenue_trend', 'live_rooms', 'upcoming_alerts'), name='dashboard overview')

# ---------------- M02 BRN: Branch & Facility Configuration
res('BRN', 'branches', 'branches', 'branches', crud='LCRU',
    acts=('deactivate', 'rotate_wifi', 'test_telegram'), igets=('wifi_qr', 'summary'), name='branch')
res('BRN', 'holidays', 'branch-holidays', 'branch_holidays', crud='LCRUD', name='branch holiday')
res('BRN', 'overrides', 'branch-overrides', 'branch_operating_overrides', crud='LCRUD', name='operating hour override')
res('BRN', 'wifi_logs', 'branch-wifi-logs', 'branch_wifi_rotations', crud='L', name='Wi-Fi rotation log')

# ---------------- M03 RMH: Rooms, Split Halls & Amenities
res('RMH', 'rooms', 'rooms', 'rooms', crud='LCRU',
    acts=('set_status', 'rotate_qr', 'deactivate'), igets=('hierarchy', 'table_qr_card'), name='room or hall')
res('RMH', 'layouts', 'room-layouts', 'room_layouts', crud='LCRUD', name='room layout')
res('RMH', 'photos', 'room-photos', 'room_photos', crud='LCD', name='room photo')
res('RMH', 'status_logs', 'room-status-logs', 'room_status_logs', crud='L', name='room status log')
res('RMH', 'maintenance', 'room-maintenance-blocks', 'room_maintenance_blocks', crud='LCRU',
    acts=('start', 'complete', 'cancel'), name='room maintenance block')
res('RMH', 'pricing_rules', 'room-pricing-rules', 'room_pricing_rules', crud='LCRUD', name='room pricing rule')

# ---------------- M04 CUS: Customer & Host Directory
res('CUS', 'customers', 'customers', 'customers', crud='LCRU',
    acts=('deactivate', 'link_telegram'), igets=('bookings', 'statement'), name='customer')
res('CUS', 'contacts', 'customer-contacts', 'customer_contacts', crud='LCRUD', name='customer contact')
res('CUS', 'briefs', 'meeting-briefs', 'digital_meeting_briefs', crud='LCRU',
    acts=('publish',), igets=('view',), name='digital meeting brief')
res('CUS', 'feedback', 'customer-feedback', 'customer_feedback', crud='LCR', name='customer feedback')

# ---------------- M05 BKG: Room & Hall Reservations
res('BKG', 'bookings', 'bookings', 'bookings', crud='LCRU',
    acts=('confirm', 'checkin', 'complete', 'reschedule', 'cancel', 'auto_release', 'add_equipment'),
    gets=('calendar', 'split_hall_grid', 'availability'), igets=('timeline', 'checkin_qr'),
    name='booking', idem=True)
res('BKG', 'public_booking', 'public/bookings', 'bookings', crud='',
    gets=('availability',), cacts=('create',), name='public booking', idem=True)
res('BKG', 'attendees', 'booking-attendees', 'booking_attendees', crud='LCRUD',
    acts=('checkin',), name='booking attendee')
res('BKG', 'lock_events', 'booking-lock-events', 'booking_lock_events', crud='L', name='booking lock event')
res('BKG', 'status_history', 'booking-status-history', 'booking_status_history', crud='L', name='booking status history')
res('BKG', 'reschedules', 'booking-reschedules', 'booking_reschedules', crud='L', name='booking reschedule log')
res('BKG', 'beo', 'beo-documents', 'beo_documents', crud='LR',
    cacts=('generate_beo',), acts=('finalize', 'distribute'), igets=('download',), name='BEO document', idem=True)

# ---------------- M06 CAT: Snacks, Coffee Breaks & Catering
res('CAT', 'items', 'catering-items', 'catering_items', crud='LCRUD',
    acts=('toggle_availability',), name='catering menu item')
res('CAT', 'packages', 'catering-packages', 'catering_packages', crud='LCRUD', name='catering package')
res('CAT', 'orders', 'catering-orders', 'booking_catering_orders', crud='LCRU',
    acts=('prepare', 'deliver', 'cancel', 'trigger_pantry_alert'),
    gets=('pantry_queue',), name='catering order', idem=True)
res('CAT', 'order_items', 'catering-order-items', 'booking_catering_items', crud='LCD', name='catering order line')
res('CAT', 'prep_logs', 'pantry-prep-logs', 'pantry_prep_logs', crud='L', name='pantry prep log')

# ---------------- M07 EQP: AV & Digital Equipment Management
res('EQP', 'items', 'equipment-items', 'equipment_items', crud='LCRUD',
    gets=('availability',), name='equipment item')
res('EQP', 'fixed', 'room-fixed-equipment', 'room_fixed_equipment', crud='LCRD', name='room fixed equipment')
res('EQP', 'booking_equipment', 'booking-equipment', 'booking_equipment', crud='LCRD', name='booking equipment add-on')
res('EQP', 'checklists', 'equipment-checklists', 'equipment_checklists', crud='LCR',
    acts=('verify', 'flag_issue'), gets=('upcoming_15m',), name='IT equipment checklist')
res('EQP', 'maintenance_logs', 'equipment-maintenance', 'equipment_maintenance_logs', crud='LCR',
    acts=('resolve',), name='equipment maintenance log')

# ---------------- M08 SUP: In-Room Table QR Hub & IT Support
res('SUP', 'table_hub', 'public/room', 'rooms', crud='',
    gets=('info', 'wifi_qr', 'snack_menu'), cacts=('order_snacks', 'report_issue'),
    name='in-room Table QR hub', idem=True)
res('SUP', 'tickets', 'support-tickets', 'support_tickets', crud='LCRU',
    acts=('acknowledge', 'assign', 'resolve'), gets=('live_board', 'sla_summary'),
    name='support ticket', idem=True)
res('SUP', 'ticket_events', 'support-ticket-events', 'support_ticket_events', crud='L', name='support ticket event')
res('SUP', 'wifi_scans', 'wifi-qr-scans', 'wifi_qr_scans', crud='L', gets=('stats',), name='Wi-Fi QR scan telemetry')
res('SUP', 'sla_policies', 'sla-policies', 'sla_policies', crud='LRU', name='SLA policy')

# ---------------- M09 SIG: Door Tablets & Lobby Digital Signage
res('SIG', 'devices', 'signage-devices', 'signage_devices', crud='LCRUD',
    acts=('rotate_token', 'heartbeat'), name='signage device')
res('SIG', 'announcements', 'signage-announcements', 'signage_announcements', crud='LCRUD', name='lobby signage announcement')
res('SIG', 'heartbeats', 'signage-heartbeats', 'signage_heartbeats', crud='L', name='signage heartbeat log')
res('SIG', 'door', 'public/display/room', 'rooms', crud='',
    gets=('status',), cacts=('checkin',), name='door tablet display', idem=True)
res('SIG', 'lobby', 'public/display/lobby', 'branches', crud='',
    gets=('schedule',), name='lobby signage board')

# ---------------- M10 BIL: Billing, KHQR Payments & Invoicing
res('BIL', 'invoices', 'invoices', 'invoices', crud='LCRU',
    acts=('issue', 'cancel', 'recalculate'), igets=('pdf',), name='invoice', idem=True)
res('BIL', 'invoice_items', 'invoice-items', 'invoice_items', crud='LCRD', name='invoice line item')
res('BIL', 'payments', 'payments', 'payments', crud='LCR',
    acts=('void',), igets=('receipt',), name='payment', idem=True)
res('BIL', 'khqr', 'khqr-transactions', 'khqr_transactions', crud='LR',
    cacts=('generate_khqr', 'callback', 'simulate_sandbox'), igets=('status',), name='Bakong KHQR transaction', idem=True)
res('BIL', 'refunds', 'refunds', 'refunds', crud='LCR',
    acts=('approve', 'reject', 'refund_post', 'cancel'), name='refund', idem=True)
res('BIL', 'payment_methods', 'payment-methods', 'payment_methods', crud='LCRU', name='payment method')
res('BIL', 'exports', 'accounting-exports', 'accounting_export_batches', crud='LR',
    cacts=('export_batch',), acts=('lock', 'reopen'), igets=('download',), name='accounting export batch', idem=True)

# ---------------- M11 TLG: Telegram Bot, Mini App & Notifications
res('TLG', 'webhook', 'telegram/webhook', 'telegram_webhook_events', crud='',
    cacts=('receive',), name='Telegram webhook')
res('TLG', 'webhook_events', 'telegram/events', 'telegram_webhook_events', crud='LR', name='Telegram webhook log')
res('TLG', 'miniapp', 'telegram/miniapp', 'customers', crud='',
    cacts=('auth',), name='Telegram Mini App session')
res('TLG', 'templates', 'notification-templates', 'notification_templates', crud='LCRU', name='notification template')
res('TLG', 'notifications', 'notifications', 'notifications', crud='L',
    acts=('read',), cacts=('readall',), name='in-app notification')
res('TLG', 'deliveries', 'notification-deliveries', 'notification_deliveries', crud='L',
    acts=('retry',), name='notification delivery')

# ---------------- M12 RPT: Reports, BEO & Analytics
res('RPT', 'reports', 'reports', 'report_runs', crud='LR',
    cacts=('run',), igets=('download',), gets=('catalog',), name='report run')
res('RPT', 'doc_templates', 'document-templates', 'document_templates', crud='LCRU', name='document template')

# ---------------- M13 IAM: Identity, Access & Audit
res('IAM', 'auth', 'auth', 'users', crud='',
    cacts=('login', 'refresh', 'password_forgot', 'password_reset', 'mfa_verify', 'switch_branch', 'logout'),
    gets=('me',), name='authentication')
res('IAM', 'mfa', 'auth/mfa', 'users', crud='',
    cacts=('enrol', 'verify'), name='MFA enrolment')
res('IAM', 'users', 'users', 'users', crud='LCRU',
    acts=('deactivate', 'reset_password'), name='staff user')
res('IAM', 'roles', 'roles', 'roles', crud='LCRU',
    acts=('set_permissions',), name='RBAC role')
res('IAM', 'permissions', 'permissions', 'permissions', crud='L', name='permission catalogue')
res('IAM', 'sessions', 'sessions', 'user_sessions', crud='L', acts=('revoke',), name='user session')
res('IAM', 'audit', 'audit-logs', 'audit_logs', crud='LR', gets=('export',), name='audit log')

# ---------------- M14 ADM: System Administration & Integrations
res('ADM', 'settings', 'settings', 'system_settings', crud='LRU', name='system setting')
res('ADM', 'currencies', 'currencies', 'currencies', crud='L', name='currency')
res('ADM', 'exchange_rates', 'exchange-rates', 'exchange_rates', crud='LCR', name='exchange rate')
res('ADM', 'tax_codes', 'tax-codes', 'tax_codes', crud='LCRU', name='tax code')
res('ADM', 'sequences', 'numbering-sequences', 'numbering_sequences', crud='LRU', name='numbering sequence')
res('ADM', 'arq_jobs', 'arq-jobs', 'arq_job_runs', crud='L', cacts=('run_ghost_sweep',), name='ARQ background job')
res('ADM', 'backups', 'backups', 'backup_runs', crud='L', cacts=('trigger_backup',), name='database backup')
res('ADM', 'health', 'health', 'system_settings', crud='', gets=('live', 'ready'), name='health check')

# ---------------- Action -> Permission letter
ACTION_LETTER = {
    'list': 'V', 'get': 'V', 'create': 'C', 'update': 'U', 'delete': 'D',
    'confirm': 'P', 'checkin': 'P', 'complete': 'P', 'reschedule': 'U', 'cancel': 'X',
    'auto_release': 'P', 'add_equipment': 'U', 'generate_beo': 'E', 'finalize': 'A', 'distribute': 'P',
    'prepare': 'P', 'deliver': 'P', 'trigger_pantry_alert': 'P', 'toggle_availability': 'U',
    'verify': 'P', 'flag_issue': 'P', 'resolve': 'P', 'acknowledge': 'P', 'assign': 'U',
    'start': 'P', 'set_status': 'U', 'rotate_qr': 'M', 'rotate_wifi': 'M', 'rotate_token': 'M',
    'test_telegram': 'M', 'deactivate': 'M', 'link_telegram': 'U', 'publish': 'P',
    'heartbeat': 'P', 'issue': 'P', 'recalculate': 'U', 'void': 'X',
    'generate_khqr': 'P', 'callback': 'P', 'simulate_sandbox': 'M',
    'approve': 'A', 'reject': 'J', 'refund_post': 'P', 'export_batch': 'E', 'lock': 'A', 'reopen': 'R',
    'retry': 'P', 'run': 'E', 'set_permissions': 'U', 'reset_password': 'M', 'revoke': 'X',
    'run_ghost_sweep': 'M', 'trigger_backup': 'M', 'receive': 'P', 'auth': 'P',
    'order_snacks': 'C', 'report_issue': 'C', 'read': 'U', 'readall': 'U',
}

ACTION_DESC = {
    'confirm': 'Confirm a pending booking after deposit verification or manager override.',
    'checkin': 'Check in a host/meeting via reception desk or door tablet checkin_token.',
    'complete': 'Mark a checked-in booking completed and trigger room cleaning status.',
    'reschedule': 'Move booking to a new room or time slot using Redis split-hall locks.',
    'auto_release': 'Release an unchecked-in booking after ghost_release_mins and alert host via Telegram.',
    'add_equipment': 'Attach portable AV/video-conf add-ons to a booking with pool availability check.',
    'generate_beo': 'Generate a Banquet Event Order (BEO) or daily branch setup sheet PDF.',
    'prepare': 'Mark a pantry catering order as Preparing and log kitchen staff actor.',
    'deliver': 'Mark a pantry catering order as Delivered to the room.',
    'trigger_pantry_alert': 'Manually resend the 30-minute Telegram pantry preparation alert.',
    'acknowledge': 'Acknowledge a live support ticket (in Admin UI or via Telegram inline button).',
    'resolve': 'Resolve a support ticket and update the Telegram IT group message.',
    'rotate_wifi': 'Update branch guest Wi-Fi credentials and refresh in-room WIFI QR payloads.',
    'rotate_qr': 'Regenerate a room\'s unguessable Table QR token.',
    'generate_khqr': 'Generate an EMVCo Bakong KHQR payload in USD or KHR (sandbox or production).',
    'simulate_sandbox': 'Simulate a successful Bakong KHQR settlement in sandbox mode.',
    'export_batch': 'Generate a daily branch-scoped balanced accounting journal export.',
    'run_ghost_sweep': 'Manually invoke the ARQ ghost-release sweep job.',
}

# ---------------- Roles (staff roles in users.role + finance_officer + public/guest context)
ROLES = [
    ('hq_admin', 'HQ Admin', 'Full access across All Branches via navbar switcher; manages branches, rates, roles, backups and brand-wide analytics.'),
    ('branch_manager', 'Branch Manager', 'Full operational management scoped to assigned branch_id: rooms, bookings, BEO, catering, IT escalations, refunds and branch reports.'),
    ('receptionist', 'Receptionist', 'Front-desk operations scoped to assigned branch_id: bookings, walk-ins, check-ins, customer profiles, invoices, KHQR/cash collection and signage.'),
    ('kitchen', 'Kitchen / Pantry Staff', 'Pantry operations scoped to assigned branch_id: live catering prep queue (Preparing -> Delivered), dietary notes and menu item availability.'),
    ('it_support', 'IT Support Technician', 'Technical operations scoped to assigned branch_id: 15-min pre-meeting AV checklists, live support ticket board, Telegram Acknowledge/Resolve and equipment maintenance.'),
    ('finance_officer', 'Finance Officer', 'Financial reconciliation across assigned branch (or all branches if HQ-assigned): invoices, payments, KHQR verification, refunds, accounting exports and financial reports.'),
]

# ---------------- Module permission matrix: role -> {MOD: granted letters}
MATRIX = {
    'hq_admin': {
        'DSH': 'V', 'BRN': 'VCRUDM', 'RMH': 'VCRUDPXM', 'CUS': 'VCRUDPM',
        'BKG': 'VCRUDPXAEM', 'CAT': 'VCRUDPXM', 'EQP': 'VCRUDP', 'SUP': 'VCRUP',
        'SIG': 'VCRUDPM', 'BIL': 'VCRUDPJRAXEM', 'TLG': 'VCRUP', 'RPT': 'VCRUE',
        'IAM': 'VCRUDUXM', 'ADM': 'VCRUM',
    },
    'branch_manager': {
        'DSH': 'V', 'BRN': 'VUM', 'RMH': 'VCRUDPXM', 'CUS': 'VCRUPM',
        'BKG': 'VCRUDPXAEM', 'CAT': 'VCRUDPX', 'EQP': 'VCRUDP', 'SUP': 'VCRUP',
        'SIG': 'VCRUDPM', 'BIL': 'VCRUDPJRAXE', 'TLG': 'VUP', 'RPT': 'VE',
        'IAM': 'V', 'ADM': 'V',
    },
    'receptionist': {
        'DSH': 'V', 'BRN': 'V', 'RMH': 'VU', 'CUS': 'VCRUP',
        'BKG': 'VCRUPXE', 'CAT': 'VCRU', 'EQP': 'VCR', 'SUP': 'VCRU',
        'SIG': 'VCRU', 'BIL': 'VCRUP', 'TLG': 'V', 'RPT': 'VE',
        'IAM': '', 'ADM': '',
    },
    'kitchen': {
        'DSH': 'V', 'BRN': 'V', 'RMH': 'V', 'CUS': '',
        'BKG': 'V', 'CAT': 'VUP', 'EQP': '', 'SUP': 'VP',
        'SIG': '', 'BIL': '', 'TLG': 'V', 'RPT': 'V',
        'IAM': '', 'ADM': '',
    },
    'it_support': {
        'DSH': 'V', 'BRN': 'V', 'RMH': 'VU', 'CUS': '',
        'BKG': 'V', 'CAT': '', 'EQP': 'VCRUP', 'SUP': 'VUP',
        'SIG': 'VUPM', 'BIL': '', 'TLG': 'V', 'RPT': 'V',
        'IAM': '', 'ADM': '',
    },
    'finance_officer': {
        'DSH': 'V', 'BRN': 'V', 'RMH': 'V', 'CUS': 'V',
        'BKG': 'VE', 'CAT': 'V', 'EQP': 'V', 'SUP': '',
        'SIG': '', 'BIL': 'VCRUDPJRAXE', 'TLG': 'V', 'RPT': 'VE',
        'IAM': '', 'ADM': 'V',
    },
}
