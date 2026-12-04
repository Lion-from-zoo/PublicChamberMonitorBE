"""add_MM_links_op72

Revision ID: 01847db37850
Revises: 3793a5ae51cd
Create Date: 2026-11-28 12:35:29.396740

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import table, column


# revision identifiers, used by Alembic.
revision: str = "01847db37850"
down_revision: Union[str, Sequence[str], None] = "3793a5ae51cd"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    chamberofficiallinks_table = table(
        "chamberofficiallinks",
        column("id", sa.Integer),
        column("chamber", sa.Integer),
        column("domain", sa.String),
        column("link_type", sa.Integer),
        column("part", sa.String),
        column("params_notation", postgresql.JSONB),
        column("config", postgresql.JSONB),
    )
    chamberofficiallinks_data = [
        {
            "id": 3,
            "chamber": 27,
            "domain": "toptyumen.ru",
            "link_type": 4,
            "part": None,
            "params_notation": None,
            "config": None,
        },
        {
            "id": 4,
            "chamber": 27,
            "domain": "t-l.ru",
            "link_type": 4,
            "part": None,
            "params_notation": None,
            "config": None,
        },
        {
            "id": 5,
            "chamber": 27,
            "domain": "tumentoday.ru",
            "link_type": 4,
            "part": None,
            "params_notation": None,
            "config": None,
        },
        {
            "id": 6,
            "chamber": 27,
            "domain": "fedpress.ru",
            "link_type": 4,
            "part": None,
            "params_notation": None,
            "config": None,
        },
    ]
    op.bulk_insert(chamberofficiallinks_table, chamberofficiallinks_data)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DELETE FROM chamberofficiallinks WHERE id IN (3, 4, 5, 6)")
