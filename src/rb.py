from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any


def _serialize(value: Any) -> Any:
    if isinstance(value, RBBase):
        return value.to_dict()
    if isinstance(value, dict):
        return {k: _serialize(v) for k, v in value.items() if v is not None}
    if isinstance(value, (list, tuple, set)):
        return [_serialize(v) for v in value]
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)  # или str(value), если важна точность
    return value


class RBBase:
    # def __init__(self) -> None:
    #     pass

    # def to_dict(self) -> dict:
    #     data = {}
    #     filter_data = {key: value for key, value in data.items() if value is not None}
    #     return filter_data
    __rb_exclude__: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return {
            key: _serialize(value)
            for key, value in vars(self).items()
            if value is not None
            and not key.startswith("_")
            and key not in self.__rb_exclude__
        }


class RBDistrict(RBBase):
    def __init__(self, id: int | None = None, name: str | None = None) -> None:
        self.id = id
        self.name = name

    def to_dict(self) -> dict:
        data = {"id": self.id, "name": self.name}
        filter_data = {key: value for key, value in data.items() if value is not None}
        return filter_data


class RBPublicChamber(RBBase):
    def __init__(
        self,
        id: int | None = None,
        full_name: str | None = None,
        short_name: str | None = None,
        district_id: int | None = None,
    ) -> None:
        self.id = id
        self.full_name = full_name
        self.short_name = short_name
        self.district_id = district_id

    def to_dict(self) -> dict:
        data = {
            "id": self.id,
            "full_name": self.full_name,
            "short_name": self.short_name,
            "district_id": self.district_id,
        }
        filter_data = {key: value for key, value in data.items() if value is not None}
        return filter_data


class RBChamberOfficialLink(RBBase):
    def __init__(
        self,
        id: int | None = None,
        chamber: int | None = None,
        link_type: int | None = None,
    ) -> None:
        self.id = id
        self.chamber = chamber
        self.link_type = link_type

    def to_dict(self) -> dict:
        data = {
            "id": self.id,
            "chamber": self.chamber,
            "link_type": self.link_type,
        }
        filter_data = {key: value for key, value in data.items() if value is not None}
        return filter_data


class RBChamberMember(RBBase):
    def __init__(
        self,
        id: int | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
        surname: str | None = None,
        vk_page: str | None = None,
        ok_page: str | None = None,
        chamber: int | None = None,
    ) -> None:
        self.id = id
        self.first_name = first_name
        self.last_name = last_name
        self.surname = surname
        self.vk_page = vk_page
        self.ok_page = ok_page
        self.chamber = chamber

    def to_dict(self) -> dict:
        data = {
            "id": self.id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "surname": self.surname,
            "vk_page": self.vk_page,
            "ok_page": self.ok_page,
            "chamber": self.chamber,
        }
        filter_data = {key: value for key, value in data.items() if value is not None}
        return filter_data


class RBActivity(RBBase):
    def __init__(
        self,
        id: int | None = None,
        link_os: str | None = None,
        link_vk: str | None = None,
        title: str | None = None,
        kind: int | None = None,
        event_kind: int | None = None,
        chamber: int | None = None,
        chamber_role: int | None = None,
        published_at: date | None = None,
        entitis: str | None = None,
        content: str | None = None,
        summury: str | None = None,
    ):
        self.id = id
        self.link_os = link_os
        self.link_vk = link_vk
        self.title = title
        self.kind = kind
        self.event_kind = event_kind
        self.chamber = chamber
        self.chamber_role = chamber_role
        self.published_at = published_at
        self.entitis = entitis
        self.content = content
        self.summury = summury

    def to_dict(self):
        data = {
            "id": self.id,
            "link_os": self.link_os,
            "link_vk": self.link_vk,
            "title": self.title,
            "kind": self.kind,
            "event_kind": self.event_kind,
            "chamber": self.chamber,
            "chamber_role": self.chamber_role,
            "published_at": self.published_at,
            "entitis": self.entitis,
            "content": self.content,
            "summury": self.summury,
        }
        filter_data = {key: value for key, value in data.items() if value is not None}
        return filter_data


class RBMemberActivity(RBBase):
    def __init__(
        self,
        id: int | None = None,
        act_id: int | None = None,
        member_id: int | None = None,
    ):
        self.id = id
        self.activity_id = act_id
        self.member_id = member_id

    def to_dict(self):
        data = {
            "id": self.id,
            "acttivity": self.activity_id,
            "member": self.member_id,
        }
        filter_data = {key: value for key, value in data.items() if value is not None}
        return filter_data


class RBActivityPaginatedSorted(RBBase):
    def __init__(
        self,
        page: int,
        pageSize: int,
        q: str | None = None,
        dateFrom: str | None = None,
        dateTo: str | None = None,
        kind: int | None = None,
        event_kind: int | None = None,
        chamber: int | None = None,
        chamber_role: int | None = None,
        sort: str | None = None,
    ):
        self.page = page
        self.pageSize = pageSize
        self.q = q
        self.dateFrom = dateFrom
        self.dateTo = dateTo
        self.kind = kind
        self.event_kind = event_kind
        self.chamber = chamber
        self.chamber_role = chamber_role
        self.sort = sort

    def validate(self):
        if self.pageSize > 100 or self.pageSize < 1:
            return False, f"Недопустимый размер страницы {self.pageSize}"

        elif self.page < 1:
            return False, f"Не допустимый номер старницы {self.page}"
        elif (not self.dateTo is None or not self.dateFrom is None) and (
            datetime.strptime(self.dateFrom, "%Y-%m-%d").date()
            > datetime.strptime(self.dateTo, "%Y-%m-%d").date()
        ):
            return False, f"Не верный диапазон дат {self.dateFrom}, {self.dateTo}"

        return True, "Успех"


class RBMakeReport(RBBase):
    def __init__(self, type: str, chamber: int, year: int, quarter: int | None = None):
        self.type = type
        self.year = year
        self.chamber = chamber
        self.quarter = quarter

    def validate(self):
        if self.type == "quarterly" and self.quarter is None:
            return False, "Не указан квартал для квартального отчета"

        return True, "Успех"
