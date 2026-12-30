"""SRS Baseline Schema + Single-Brand Branch-Scoped PostgreSQL Row-Level Security (RLS).

Revision ID: 20261230_0001
Revises: None
Create Date: 2026-12-30
"""

from alembic import op
from sqlalchemy import text

from app.core.database import Base
import app.models  # noqa: F401

revision = "20261230_0001"
down_revision = None
branch_labels = None
depends_on = None

RLS_BRANCH_TABLES = [
    "rooms",
    "bookings",
    "catering_items",
    "booking_catering_orders",
    "equipment_items",
    "support_tickets",
    "signage_devices",
    "invoices",
    "payments",
    "refunds",
]


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)

    if bind.dialect.name == "postgresql":
        for tbl in RLS_BRANCH_TABLES:
            op.execute(text(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY"))
            op.execute(
                text(
                    f"""
                    CREATE POLICY {tbl}_branch_isolation ON {tbl}
                    USING (
                        current_setting('app.branch_id', true) IS NULL
                        OR current_setting('app.branch_id', true) = ''
                        OR current_setting('app.branch_id', true) = 'ALL'
                        OR branch_id::text = current_setting('app.branch_id', true)
                    )
                    """
                )
            )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for tbl in RLS_BRANCH_TABLES:
            op.execute(text(f"DROP POLICY IF EXISTS {tbl}_branch_isolation ON {tbl}"))
            op.execute(text(f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY"))
    Base.metadata.drop_all(bind=bind)
