from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from src.database import async_session_maker
from src.models import (
    Activity,
    ActivityInMM,
    Base,
    ChamberMember,
    ChamberOfficialLink,
    District,
    LinkType,
    MemberActivity,
    PublicChamber,
)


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


class MemberActivityDAO(BaseDAO):
    model = MemberActivity


class ActivityInMMDAO(BaseDAO):
    model = ActivityInMM
