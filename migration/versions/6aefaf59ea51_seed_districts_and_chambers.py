"""seed_districts_and_chambers

Revision ID: 6aefaf59ea51
Revises: 869c347ce911
Create Date: 2026-10-26 10:17:30.939009

"""

from typing import Sequence, Union  # noqa: I001, UP035

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "6aefaf59ea51"
down_revision: Union[str, Sequence[str], None] = "869c347ce911"  # noqa: UP007
branch_labels: Union[str, Sequence[str], None] = None  # noqa: UP007
depends_on: Union[str, Sequence[str], None] = None  # noqa: UP007


def upgrade() -> None:
    """Upgrade schema."""
    districts_table = sa.table(
        "districts",
        sa.column("id", sa.Integer),
        sa.column("name", sa.String),
    )
    publicchambers_table = sa.table(
        "publicchambers",
        sa.column("id", sa.Integer),
        sa.column("full_name", sa.String),
        sa.column("short_name", sa.String),
        sa.column("district", sa.Integer),
        sa.column("special_notes", sa.String),
    )

    # 2. Данные для вставки
    districts_data = [
        {"id": 1, "name": "город Тюмень"},
        {"id": 2, "name": "Тюменский муниципальный округ"},
        {"id": 3, "name": "Абатский муниципальный округ"},
        {"id": 4, "name": "Армизонский муниципальный округ"},
        {"id": 5, "name": "Аромашевский муниципальный округ"},
        {"id": 6, "name": "Бердюжский муниципальный округ"},
        {"id": 7, "name": "Вагайский муниципальный округ"},
        {"id": 8, "name": "Викуловский муниципальный округ"},
        {"id": 9, "name": "Голышмановский муниципальный округ"},
        {"id": 10, "name": "Исетский муниципальный округ"},
        {"id": 11, "name": "Ишимский муниципальный округ"},
        {"id": 12, "name": "Казанский муниципальный округ"},
        {"id": 13, "name": "Нижнетавдинский муниципальный округ"},
        {"id": 14, "name": "Омутинский муниципальный округ"},
        {"id": 15, "name": "Сладковский муниципальный округ"},
        {"id": 16, "name": "Сорокинский муниципальный округ"},
        {"id": 17, "name": "Тобольский муниципальный округ"},
        {"id": 18, "name": "Уватский муниципальный округ"},
        {"id": 19, "name": "Упоровский муниципальный округ"},
        {"id": 20, "name": "Юргинский муниципальный округ"},
        {"id": 21, "name": "Ялуторовский муниципальный округ"},
        {"id": 22, "name": "Ярковский муниципальный округ"},
        {"id": 23, "name": "город Ишим"},
        {"id": 24, "name": "Заводоуковский городской округ"},
        {"id": 25, "name": "город Ялуторовск"},
        {"id": 26, "name": "город Тобольск"},
        {"id": 27, "name": "Тюменская область"},
    ]
    chambers_data = [
        {
            "id": 1,
            "full_name": "Общественная палата города Тюмени",
            "short_name": "ОП г. Тюмень",
            "district": 1,
            "special_notes": None,
        },
        {
            "id": 2,
            "full_name": "Общественная палата Тюменского муниципального округа",
            "short_name": "ОП Тюменского МО",
            "district": 2,
            "special_notes": None,
        },
        {
            "id": 3,
            "full_name": "Общественная палата (Совет) Абатского муниципального округа",
            "short_name": "ОП Абатского МО",
            "district": 3,
            "special_notes": None,
        },
        {
            "id": 4,
            "full_name": "Общественный совет Армизонского муниципального округа",
            "short_name": "ОС Армизонского МО",
            "district": 4,
            "special_notes": None,
        },
        {
            "id": 5,
            "full_name": "Общественная палата (Совет) Аромашевского муниципального округа",
            "short_name": "ОП Аромашевского МО",
            "district": 5,
            "special_notes": None,
        },
        {
            "id": 6,
            "full_name": "Общественная палата (Совет) Бердюжского муниципального округа",
            "short_name": "ОП Бердюжского МО",
            "district": 6,
            "special_notes": None,
        },
        {
            "id": 7,
            "full_name": "Общественная палата (Совет) Вагайского муниципального округа",
            "short_name": "ОП Вагайского МО",
            "district": 7,
            "special_notes": None,
        },
        {
            "id": 8,
            "full_name": "Общественная палата (Совет) Викуловского муниципального округа",
            "short_name": "ОП Викуловского МО",
            "district": 8,
            "special_notes": None,
        },
        {
            "id": 9,
            "full_name": "Общественная палата (Совет) Голышмановского муниципального округа",
            "short_name": "ОП Голышмановского МО",
            "district": 9,
            "special_notes": None,
        },
        {
            "id": 10,
            "full_name": "Общественная палата (Совет) Исетского муниципального округа",
            "short_name": "ОП Исетского МО",
            "district": 10,
            "special_notes": None,
        },
        {
            "id": 11,
            "full_name": "Общественная палата (Совет) Ишимского муниципального округа",
            "short_name": "ОП Ишимского МО",
            "district": 11,
            "special_notes": None,
        },
        {
            "id": 12,
            "full_name": "Общественная палата (Совет) Казанского муниципального округа",
            "short_name": "ОП Казанского МО",
            "district": 12,
            "special_notes": None,
        },
        {
            "id": 13,
            "full_name": "Общественная палата Нижнетавдинского муниципального округа",
            "short_name": "ОП Нижнетавдинского МО",
            "district": 13,
            "special_notes": None,
        },
        {
            "id": 14,
            "full_name": "Общественная палата Омутинского муниципального округа",
            "short_name": "ОП Омутинского МО",
            "district": 14,
            "special_notes": None,
        },
        {
            "id": 15,
            "full_name": "Общественная палата (Совет) Сладковского муниципального округа",
            "short_name": "ОП Сладковского МО",
            "district": 15,
            "special_notes": None,
        },
        {
            "id": 16,
            "full_name": "Общественная палата (Совет) Сорокинского муниципального округа",
            "short_name": "ОП Сорокинского МО",
            "district": 16,
            "special_notes": None,
        },
        {
            "id": 17,
            "full_name": "Общественная палата Тобольского муниципального округа",
            "short_name": "ОП Тобольского МО",
            "district": 17,
            "special_notes": None,
        },
        {
            "id": 18,
            "full_name": "Общественная палата (Совет) Уватского муниципального округа",
            "short_name": "ОП Уватского МО",
            "district": 18,
            "special_notes": None,
        },
        {
            "id": 19,
            "full_name": "Общественная палата (Совет) Упоровского муниципального округа",
            "short_name": "ОП Упоровского МО",
            "district": 19,
            "special_notes": None,
        },
        {
            "id": 20,
            "full_name": "Общественный Совет при администрации Юргинского муниципального округа",
            "short_name": "ОС Юргинского МО",
            "district": 20,
            "special_notes": None,
        },
        {
            "id": 21,
            "full_name": "Общественный Совет Ялуторовского муниципального округа",
            "short_name": "ОС Ялуторовского МО",
            "district": 21,
            "special_notes": None,
        },
        {
            "id": 22,
            "full_name": "Общественная палата Ярковского муниципального округа",
            "short_name": "ОП Ярковского МО",
            "district": 22,
            "special_notes": None,
        },
        {
            "id": 23,
            "full_name": "Общественный Совет (палата) города Ишима",
            "short_name": "ОС г. Ишим",
            "district": 23,
            "special_notes": None,
        },
        {
            "id": 24,
            "full_name": "Общественная палата Заводоуковского городского округа",
            "short_name": "ОП Заводоуковского ГО",
            "district": 24,
            "special_notes": None,
        },
        {
            "id": 25,
            "full_name": "Общественная палата (Совет) города Ялуторовска",
            "short_name": "ОП г. Ялуторовск",
            "district": 25,
            "special_notes": None,
        },
        {
            "id": 26,
            "full_name": "Общественная палата города Тобольска",
            "short_name": "ОП г. Тобольск",
            "district": 26,
            "special_notes": None,
        },
        {
            "id": 27,
            "full_name": "Общественная палата Тюменской области",
            "short_name": "ОП Тюменской обл.",
            "district": 27,
            "special_notes": None,
        },
    ]

    # 3. Выполняем вставку
    op.bulk_insert(districts_table, districts_data)
    op.bulk_insert(publicchambers_table, chambers_data)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DELETE FROM publicchambers WHERE id > 0")
    op.execute("DELETE FROM districts WHERE id > 0")
