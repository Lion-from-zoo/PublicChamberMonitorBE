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
from src.utiles import dates_this_month, dates_this_year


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


class MemberActivityDAO(BaseDAO):
    model = MemberActivity


class ActivityInMMDAO(BaseDAO):
    model = ActivityInMM


class ActivityKindDAO(BaseDAO):
    model = ActivityKind


class EventKindDAO(BaseDAO):
    model = EventKind


class ChamberRoleDAO(BaseDAO):
    model = ChamberRole
