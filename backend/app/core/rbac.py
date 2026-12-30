"""EMRS Role-Based Access Control (RBAC) — 6 roles, 14 modules, 8 action flags."""

ACTIONS = ("view", "create", "update", "delete", "approve", "process", "cancel", "export")

MODULES: list[dict[str, str]] = [
    {"code": "dashboard", "name": "Executive Dashboard", "domain": "Overview"},
    {"code": "branches", "name": "Branches & Facilities", "domain": "Venue Setup"},
    {"code": "rooms", "name": "Rooms & Split Halls", "domain": "Venue Setup"},
    {"code": "customers", "name": "Customers & Hosts", "domain": "Operations"},
    {"code": "bookings", "name": "Reservations & BEO", "domain": "Operations"},
    {"code": "catering", "name": "Snacks & Catering", "domain": "Operations"},
    {"code": "equipment", "name": "AV & Digital Equipment", "domain": "Operations"},
    {"code": "support", "name": "Table QR & IT Support", "domain": "Operations"},
    {"code": "signage", "name": "Door & Lobby Signage", "domain": "Signage"},
    {"code": "billing", "name": "Billing, KHQR & Refunds", "domain": "Finance"},
    {"code": "telegram", "name": "Telegram & Notifications", "domain": "Integrations"},
    {"code": "reports", "name": "Reports & Analytics", "domain": "Finance"},
    {"code": "iam", "name": "Users, Roles & Audit", "domain": "Administration"},
    {"code": "admin", "name": "System Administration", "domain": "Administration"},
]

ROLE_DEFINITIONS: list[dict[str, str]] = [
    {
        "code": "hq_admin",
        "name": "HQ Admin",
        "description": "Full access across All Branches via navbar switcher; manages branches, rates, roles, backups and brand-wide analytics.",
    },
    {
        "code": "branch_manager",
        "name": "Branch Manager",
        "description": "Full operational management scoped to assigned branch: rooms, bookings, BEO, catering, IT escalations, refunds and branch reports.",
    },
    {
        "code": "receptionist",
        "name": "Receptionist",
        "description": "Front-desk operations scoped to assigned branch: bookings, walk-ins, check-ins, customer profiles, invoices, KHQR/cash collection and signage.",
    },
    {
        "code": "kitchen",
        "name": "Kitchen / Pantry Staff",
        "description": "Pantry operations scoped to assigned branch: live catering prep queue (Preparing -> Delivered), dietary notes and menu availability.",
    },
    {
        "code": "it_support",
        "name": "IT Support Technician",
        "description": "Technical operations scoped to assigned branch: 15-min pre-meeting AV checklists, live support ticket board, Telegram Acknowledge/Resolve and equipment maintenance.",
    },
    {
        "code": "finance_officer",
        "name": "Finance Officer",
        "description": "Financial reconciliation: invoices, payments, KHQR verification, refunds, accounting exports and financial reports.",
    },
]

_ALL = {a: True for a in ACTIONS}
_NONE = {a: False for a in ACTIONS}


def _flags(*allowed: str) -> dict[str, bool]:
    return {a: (a in allowed) for a in ACTIONS}


DEFAULT_RBAC_MATRIX: dict[str, dict[str, dict[str, bool]]] = {
    "hq_admin": {m["code"]: dict(_ALL) for m in MODULES},
    "branch_manager": {
        "dashboard": _flags("view"),
        "branches": _flags("view", "update"),
        "rooms": _flags("view", "create", "update", "delete", "process", "cancel"),
        "customers": _flags("view", "create", "update", "process"),
        "bookings": _flags("view", "create", "update", "delete", "approve", "process", "cancel", "export"),
        "catering": _flags("view", "create", "update", "delete", "process", "cancel"),
        "equipment": _flags("view", "create", "update", "delete", "process"),
        "support": _flags("view", "create", "update", "process"),
        "signage": _flags("view", "create", "update", "delete", "process"),
        "billing": _flags("view", "create", "update", "approve", "process", "cancel", "export"),
        "telegram": _flags("view", "update", "process"),
        "reports": _flags("view", "export"),
        "iam": _flags("view"),
        "admin": _flags("view"),
    },
    "receptionist": {
        "dashboard": _flags("view"),
        "branches": _flags("view"),
        "rooms": _flags("view", "update"),
        "customers": _flags("view", "create", "update", "process"),
        "bookings": _flags("view", "create", "update", "process", "cancel", "export"),
        "catering": _flags("view", "create", "update"),
        "equipment": _flags("view", "create"),
        "support": _flags("view", "create", "update"),
        "signage": _flags("view", "create", "update"),
        "billing": _flags("view", "create", "update", "process"),
        "telegram": _flags("view"),
        "reports": _flags("view", "export"),
        "iam": dict(_NONE),
        "admin": dict(_NONE),
    },
    "kitchen": {
        "dashboard": _flags("view"),
        "branches": _flags("view"),
        "rooms": _flags("view"),
        "customers": dict(_NONE),
        "bookings": _flags("view"),
        "catering": _flags("view", "update", "process"),
        "equipment": dict(_NONE),
        "support": _flags("view", "process"),
        "signage": dict(_NONE),
        "billing": dict(_NONE),
        "telegram": _flags("view"),
        "reports": _flags("view"),
        "iam": dict(_NONE),
        "admin": dict(_NONE),
    },
    "it_support": {
        "dashboard": _flags("view"),
        "branches": _flags("view"),
        "rooms": _flags("view", "update"),
        "customers": dict(_NONE),
        "bookings": _flags("view"),
        "catering": dict(_NONE),
        "equipment": _flags("view", "create", "update", "process"),
        "support": _flags("view", "update", "process"),
        "signage": _flags("view", "update", "process"),
        "billing": dict(_NONE),
        "telegram": _flags("view"),
        "reports": _flags("view"),
        "iam": dict(_NONE),
        "admin": dict(_NONE),
    },
    "finance_officer": {
        "dashboard": _flags("view"),
        "branches": _flags("view"),
        "rooms": _flags("view"),
        "customers": _flags("view"),
        "bookings": _flags("view", "export"),
        "catering": _flags("view"),
        "equipment": _flags("view"),
        "support": dict(_NONE),
        "signage": dict(_NONE),
        "billing": _flags("view", "create", "update", "approve", "process", "cancel", "export"),
        "telegram": _flags("view"),
        "reports": _flags("view", "export"),
        "iam": dict(_NONE),
        "admin": dict(_NONE),
    },
}
