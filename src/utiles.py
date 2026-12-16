from datetime import date, timedelta

from fastapi.responses import JSONResponse
from sqlalchemy import Select, func, select

from src.models import (
    Activity,
    ActivityKind,
    ChamberMember,
    ChamberRole,
    EventKind,
    MemberActivity,
    PublicChamber,
)


def jsn_respons_template(status_code: int, items: dict | None, error: str | None):
    return JSONResponse(
        content={"items": items, "error": error},
        status_code=status_code,
        media_type="application/json",
    )


def kind_and_role_to_dict(data: list[ActivityKind | EventKind | ChamberRole]) -> dict:
    data_dict = []
    for row in data:
        data_dict.append({"id": row.id, "name": row.name})

    return data_dict


def chamberMember_to_dict(data: list[ChamberMember]) -> dict:
    data_dict = []
    for row in data:
        data_dict.append(
            {"id": row.id, "name": f"{row.last_name} {row.first_name} {row.surname}"}
        )

    return data_dict


def publicChamber_to_dict(data: list[PublicChamber]) -> dict:
    data_dict = []
    for row in data:
        data_dict.append({"id": row.id, "name": row.full_name})

    return data_dict


def activity_to_dict(data: list[Activity]) -> dict:
    data_dict = []
    for row in data:
        data_dict.append(
            {
                "id": row.id,
                "title": row.title,
                "linkOs": row.link_os,
                "linkVk": row.link_vk,
                "kind": row.kind,
                "eventKind": row.event_kind,
                "chamber": row.chamber,
                "chamberRole": row.chamber_role,
                "date": row.published_at.strftime("%Y-%m-%d"),
                "content": row.content,
                "verify": row.verify,
            }
        )

    return data_dict


def dates_this_year() -> list[str]:
    year = date.today().year
    return [
        date(year, 1, 1),
        date(year, 12, 31),
    ]


def dates_this_month(month_id: int | None = None) -> list[str]:
    year = date.today().year
    if not month_id:
        month = date.today().month
    else:
        month = month_id
    return [
        date(year, month, 1),
        (date(year, month, 1) + timedelta(weeks=5)),
    ]


async def count_db_records(session, select_obj: Select):
    amount = await session.scalar(
        select(func.count()).select_from(select_obj.subquery())
    )
    return amount


def member_activity_to_dict(data: list[MemberActivity]):
    data_dict = []
    for row in data:
        data_dict.append(
            {
                "id": row.id,
                "member": row.member,
                "activity": row.acttivity,
            }
        )

    return data_dict
