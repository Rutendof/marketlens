"""city markets and converted records (WFP source)

Revision ID: a7c2d4e9b1f0
Revises: f93d6e8889f4
Create Date: 2026-11-04 15:30:00
"""
from collections.abc import Sequence

from alembic import op

revision: str = "a7c2d4e9b1f0"
down_revision: str | None = "f93d6e8889f4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Constraint names after the naming convention in app/core/db.py.
MARKET_TYPE = "ck_markets_market_type_valid"
RECORD_TYPE = "ck_price_records_record_type_valid"


def upgrade() -> None:
    op.drop_constraint(op.f(MARKET_TYPE), "markets", type_="check")
    op.create_check_constraint(
        op.f(MARKET_TYPE), "markets", "market_type IN ('producer', 'wholesale', 'retail', 'city')")
    op.drop_constraint(op.f(RECORD_TYPE), "price_records", type_="check")
    op.create_check_constraint(
        op.f(RECORD_TYPE), "price_records",
        "record_type IN ('observed', 'estimated', 'synthetic', 'converted')")


def downgrade() -> None:
    # Fails while city markets or converted records exist; remove the WFP dataset first.
    op.drop_constraint(op.f(RECORD_TYPE), "price_records", type_="check")
    op.create_check_constraint(
        op.f(RECORD_TYPE), "price_records", "record_type IN ('observed', 'estimated', 'synthetic')")
    op.drop_constraint(op.f(MARKET_TYPE), "markets", type_="check")
    op.create_check_constraint(
        op.f(MARKET_TYPE), "markets", "market_type IN ('producer', 'wholesale', 'retail')")
