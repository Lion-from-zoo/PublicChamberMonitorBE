"""seed_activitykind_and_eventkind

Revision ID: 3793a5ae51cd
Revises: 7715b07fd0ee
Create Date: 2026-11-20 10:45:25.245855

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "3793a5ae51cd"
down_revision: Union[str, Sequence[str], None] = "7715b07fd0ee"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    activitykinds_table = sa.table(
        "activitykinds",
        sa.column("id", sa.Integer),
        sa.column("name", sa.String),
    )
    chamberroles_table = sa.table(
        "chamberroles",
        sa.column("id", sa.Integer),
        sa.column("name", sa.String),
    )
    eventkinds_table = sa.table(
        "eventkinds",
        sa.column("id", sa.Integer),
        sa.column("name", sa.String),
    )
    activitykinds_data = [
        {"id": 1, "name": "Не определено"},
        {"id": 2, "name": "Мероприятие"},
        {"id": 3, "name": "Поздравление"},
        {"id": 4, "name": "Информационный пост"},
    ]
    chamberroles_data = [
        {"id": 1, "name": "Не определено"},
        {"id": 2, "name": "Организатор"},
        {"id": 3, "name": "Участник"},
    ]
    eventkinds_data = [
        {"id": 1, "name": "Не определено"},
        {"id": 2, "name": "заседание"},
        {"id": 3, "name": "форум"},
        {"id": 4, "name": "конференция"},
        {"id": 5, "name": "круглый стол"},
        {"id": 6, "name": "слушания"},
        {"id": 7, "name": "акция"},
        {"id": 8, "name": "совещание"},
        {"id": 9, "name": "семинар"},
        {"id": 10, "name": "встреча"},
        {"id": 11, "name": "приём граждан"},
    ]
    op.bulk_insert(activitykinds_table, activitykinds_data)
    op.bulk_insert(eventkinds_table, eventkinds_data)
    op.bulk_insert(chamberroles_table, chamberroles_data)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DELETE FROM activitykinds WHERE id IN (1, 2, 3, 4)")
    op.execute("DELETE FROM chamberroles WHERE id IN (1, 2, 3)")
    op.execute("DELETE FROM eventkinds WHERE id IN (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)")
