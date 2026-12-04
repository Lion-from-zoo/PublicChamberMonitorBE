"""seed_linkType_and_official_links

Revision ID: 45363fdc11e9
Revises: 7b6312bf62b4
Create Date: 2026-11-06 11:02:31.413107

"""

from typing import Sequence, Union  # noqa: I001, UP035

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import table, column


# revision identifiers, used by Alembic.
revision: str = "45363fdc11e9"
down_revision: Union[str, Sequence[str], None] = "7b6312bf62b4"  # noqa: UP007
branch_labels: Union[str, Sequence[str], None] = None  # noqa: UP007
depends_on: Union[str, Sequence[str], None] = None  # noqa: UP007


def upgrade() -> None:
    """Upgrade schema."""
    linktypes_table = table(
        "linktypes",
        column("id", sa.Integer),
        column("name", sa.String),
    )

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

    # 2. Данные для вставки
    linktypes_data = [
        {"id": 1, "name": "OS"},
        {"id": 2, "name": "VK"},
        {"id": 3, "name": "OK"},
        {"id": 4, "name": "MM"},
    ]
    config_for_op72 = {
        "source_type": "pdf",
        "list_page": {
            "data": {
                "article_links": {
                    "type": "css",
                    "query": "a[href$='.pdf']",
                    "attribute": "href",
                    "is_list": True,
                }
            }
        },
        "detail_page": {
            "fields": {"content": [{"type": "pdf_text", "clean_whitespace": True}]}
        },
    }
    pn = {
        "month": {"local_name": "month", "default": "january", "type": "string"},
        "year": {"local_name": "year", "default": "2026"},
        "format": {"local_name": "format", "default": ".html"},
    }
    chamberofficiallinks_data = [
        {
            "id": 1,
            "chamber": 27,
            "domain": "www.op72.ru",
            "link_type": 1,
            "part": None,
            "params_notation": pn,
            "config": config_for_op72,
        },
        {
            "id": 2,
            "chamber": 27,
            "domain": "oprf_72",
            "link_type": 2,
            "part": None,
            "params_notation": None,
            "config": None,
        },
    ]
    op.bulk_insert(linktypes_table, linktypes_data)
    op.bulk_insert(chamberofficiallinks_table, chamberofficiallinks_data)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DELETE FROM chamberofficiallinks WHERE id IN (1, 2)")
    op.execute("DELETE FROM linktypes WHERE id IN (1, 2, 3, 4)")
