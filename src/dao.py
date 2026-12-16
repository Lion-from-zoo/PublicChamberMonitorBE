import datetime
from datetime import timedelta
from typing import ClassVar

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy import delete as sqlalchemy_delete
from sqlalchemy import update as sqlalchemy_update
from sqlalchemy.exc import SQLAlchemyError

from src.database import async_session_maker
from src.models import (
    Activity,
    ActivityInMM,
    ActivityKind,
    Base,
    ChamberMember,
    ChamberOfficialLink,
    ChamberRole,
    District,
    EventKind,
    LinkType,
    MemberActivity,
    PublicChamber,
)
from src.utiles import count_db_records, dates_this_month, dates_this_year


class BaseDAO:
    model = Base

    @classmethod
    async def get_all(cls):
        async with async_session_maker() as session:
            query = select(cls.model)
            result = await session.execute(query)
            return result.scalars().all()

    @classmethod
    async def find_all(cls, **filter_by):
        async with async_session_maker() as session:
            query = select(cls.model).filter_by(**filter_by)
            result = await session.execute(query)
            return result.scalars().all()

    @classmethod
    async def find_one_or_none_by_id(cls, data_id: int):
        async with async_session_maker() as session:
            query = select(cls.model).filter_by(id=data_id)
            result = await session.execute(query)
            return result.scalar_one_or_none()

    @classmethod
    async def add(cls, **values):
        async with async_session_maker() as session, session.begin():
            new_instance = cls.model(**values)
            session.add(new_instance)
            try:
                await session.commit()
            except SQLAlchemyError as e:
                await session.rollback()
                raise e
            return new_instance

    @classmethod
    async def update(cls, filter_by, **values):
        async with async_session_maker() as session, session.begin():
            query = (
                sqlalchemy_update(cls.model)
                .where(*[getattr(cls.model, k) == v for k, v in filter_by.items()])
                .values(**values)
                .execution_options(synchronize_session="fetch")
            )
            result = await session.execute(query)
            try:
                await session.commit()
            except SQLAlchemyError as e:
                await session.rollback()
                raise e
            return result.rowcount

    @classmethod
    async def delete(cls, id):
        if not id:
            raise ValueError("Необходимо указать хотя бы один параметр для удаления.")

        async with async_session_maker() as session, session.begin():
            query = sqlalchemy_delete(cls.model).filter_by(id=id)
            result = await session.execute(query)
            try:
                await session.commit()
            except SQLAlchemyError as e:
                await session.rollback()
                raise e
            return result.rowcount


class DistrictDAO(BaseDAO):
    model = District


class PublicChamberDAO(BaseDAO):
    model = PublicChamber


class ChamberMemberDAO(BaseDAO):
    model = ChamberMember


class LinkTypeDAO(BaseDAO):
    model = LinkType


class ChamberOfficialLinkDAO(BaseDAO):
    model = ChamberOfficialLink


class ActivityDAO(BaseDAO):
    model = Activity
    SORT_MODES: ClassVar[dict] = {
        "date_asc": (Activity.published_at, asc),
        "date_desc": (Activity.published_at, desc),
        "title_asc": (Activity.title, asc),
        "title_desc": (Activity.title, desc),
    }

    async def get_stats(chamber_ids: list[int]):
        total = 0
        this_year = 0
        this_month = 0
        by_chamber = []
        byMonth = []
        this_year_dateFrom, this_year_dateTo = dates_this_year()
        this_month_dateFrom, this_month_dateTo = dates_this_month()
        async with async_session_maker() as session:
            base = select(Activity)
            total = await session.scalar(
                select(func.count()).select_from(base.subquery())
            )

            base_year = base.where(Activity.published_at >= this_year_dateFrom)
            base_year = base_year.where(Activity.published_at < this_year_dateTo)
            this_year = await session.scalar(
                select(func.count()).select_from(base_year.subquery())
            )

            base_month = base_year.where(Activity.published_at >= this_month_dateFrom)
            base_month = base_month.where(Activity.published_at < this_month_dateTo)
            this_month = await session.scalar(
                select(func.count()).select_from(base_month.subquery())
            )

            for ch_id in chamber_ids:
                base_ch_id = base.filter_by(chamber=ch_id)
                count = await session.scalar(
                    select(func.count()).select_from(base_ch_id.subquery())
                )
                by_chamber.append({"id": ch_id, "count": count})

            for month_id in range(1, 13):
                month_dateFrom, month_dateTo = dates_this_month(month_id)
                base_month = base_year.where(Activity.published_at >= month_dateFrom)
                base_month = base_month.where(Activity.published_at < month_dateTo)
                month_count = await session.scalar(
                    select(func.count()).select_from(base_month.subquery())
                )
                byMonth.append(month_count)

        return {
            "total": total,
            "thisYear": this_year,
            "lastMonth": this_month,
            "byChamber": by_chamber,
            "byMonth": byMonth,
        }

    async def find_sort(
        filter_by: dict,
        q: str | None,
        dateFrom: str | None,
        dateTo: str | None,
        page: int,
        page_size: int,
        sort_mode: str = "date_desc",
    ):
        verified = 0
        sort = ActivityDAO.SORT_MODES.get(sort_mode)
        if sort is None:
            raise ValueError(f"Unknown sort_mode: {sort_mode!r}")
        column, direction = sort

        async with async_session_maker() as session:
            base = select(Activity)
            if filter_by and len(filter_by) != 0:
                base = base.filter_by(**filter_by)

            if q:
                q = q.strip()
                if q:
                    base = base.where(
                        or_(
                            Activity.title.icontains(q, autoescape=True),
                            Activity.content.icontains(q, autoescape=True),
                        )
                    )

            if dateFrom is not None:
                dateFrom = datetime.datetime.strptime(dateFrom, "%Y-%m-%d").date()
                base = base.where(Activity.published_at >= dateFrom)

            if dateTo is not None:
                dateTo = datetime.datetime.strptime(dateTo, "%Y-%m-%d").date()
                base = base.where(Activity.published_at < (dateTo + timedelta(days=1)))

            total = await session.scalar(
                select(func.count()).select_from(base.subquery())
            )

            base_verified = base.filter_by(verify=True)
            verified = await session.scalar(
                select(func.count()).select_from(base_verified.subquery())
            )

            stmt = (
                base.order_by(direction(column))
                .limit(page_size)
                .offset((page - 1) * page_size)
            )

            result = await session.execute(stmt)
            items = result.scalars().all()

        return {
            "items": items,
            "verified": verified,
            "total": total,
            "page": page,
            "pageSize": page_size,
            "pages": (total + page_size - 1) // page_size if total else 0,
        }

    async def get_report_stats_data(chamber: int, date_from, date_to):
        async with async_session_maker() as session:
            base = select(Activity)
            chambers_activities = base.filter_by(chamber=chamber)

            chambers_activities = chambers_activities.where(
                Activity.published_at >= date_from
            )
            chambers_activities = chambers_activities.where(
                Activity.published_at < date_to
            )

            result = await session.execute(chambers_activities)
            items = result.scalars().all()

            amount = await count_db_records(session, chambers_activities)
            chambers_activities_e = chambers_activities.where(Activity.kind == 2)
            chambers_activities_c = chambers_activities.where(Activity.kind == 3)
            chambers_activities_i = chambers_activities.where(Activity.kind == 4)
            chambers_activities_o = chambers_activities.where(Activity.kind == 1)

            amount_e = await count_db_records(session, chambers_activities_e)
            amount_c = await count_db_records(session, chambers_activities_c)
            amount_i = await count_db_records(session, chambers_activities_i)
            amount_o = await count_db_records(session, chambers_activities_o)

            chambers_activities_e_list_amounts = []

            for i in range(1, 12):
                chambers_activities_e_i = chambers_activities.where(
                    Activity.event_kind == i
                )
                amount_e_i = await count_db_records(session, chambers_activities_e_i)
                chambers_activities_e_list_amounts.append(amount_e_i)

            return {
                "items": items,
                "stats": {
                    "amount": {
                        "Всего": amount,
                        "Мероприятия": amount_e,
                        "Поздравления": amount_c,
                        "Информационные посты": amount_i,
                        "Прочее": amount_o,
                    },
                    "event_types": {
                        "заседание": chambers_activities_e_list_amounts[1],
                        "форум": chambers_activities_e_list_amounts[2],
                        "конференция": chambers_activities_e_list_amounts[3],
                        "круглый_стол": chambers_activities_e_list_amounts[4],
                        "слушания": chambers_activities_e_list_amounts[5],
                        "акция": chambers_activities_e_list_amounts[6],
                        "совещание": chambers_activities_e_list_amounts[7],
                        "семинар": chambers_activities_e_list_amounts[8],
                        "встреча": chambers_activities_e_list_amounts[9],
                        "приём_граждан": chambers_activities_e_list_amounts[10],
                        "другое": chambers_activities_e_list_amounts[0],
                    },
                },
            }


class MemberActivityDAO(BaseDAO):
    model = MemberActivity

    async def filter_by_activities_id(ids):
        async with async_session_maker() as session:
            base = select(MemberActivity)
            filtered = base.where(MemberActivity.acttivity.in_(ids))
            result = await session.execute(filtered)
            items = result.scalars().all()

            return items


class ActivityInMMDAO(BaseDAO):
    model = ActivityInMM


class ActivityKindDAO(BaseDAO):
    model = ActivityKind


class EventKindDAO(BaseDAO):
    model = EventKind


class ChamberRoleDAO(BaseDAO):
    model = ChamberRole
