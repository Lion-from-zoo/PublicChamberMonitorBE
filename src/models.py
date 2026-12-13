from datetime import date
from typing import Any

from sqlalchemy import ForeignKey, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base, int_pk, str_null_true, str_uniq, str_uniq_null_true


class District(Base):
    id: Mapped[int_pk]
    name: Mapped[str_uniq]

    def __str__(self) -> str:
        return f"{self.name}"

    def __repr__(self) -> str:
        return str(self)


class PublicChamber(Base):
    id: Mapped[int_pk]
    full_name: Mapped[str]
    short_name: Mapped[str]
    district: Mapped[int] = mapped_column(ForeignKey("districts.id"), nullable=False)
    special_notes: Mapped[str_null_true]

    def __str__(self) -> str:
        return self.full_name

    def __repr__(self) -> str:
        return str(self)


class ChamberMember(Base):
    id: Mapped[int_pk]
    first_name: Mapped[str]
    last_name: Mapped[str]
    surname: Mapped[str_null_true]
    vk_page: Mapped[str_null_true]
    ok_page: Mapped[str_null_true]
    chamber: Mapped[int] = mapped_column(
        ForeignKey("publicchambers.id"), nullable=False
    )

    def __str__(self) -> str:
        return f"{self.last_name} {self.first_name} {self.surname}"

    def __repr__(self) -> str:
        return str(self)


class LinkType(Base):
    id: Mapped[int_pk]
    name: Mapped[str_uniq]

    def __str__(self) -> str:
        return f"{self.name}"

    def __repr__(self) -> str:
        return str(self)


class ChamberOfficialLink(Base):
    id: Mapped[int_pk]
    chamber: Mapped[int] = mapped_column(
        ForeignKey("publicchambers.id"), nullable=False
    )
    domain: Mapped[str]
    link_type: Mapped[int] = mapped_column(ForeignKey("linktypes.id"), nullable=False)
    part: Mapped[str_null_true]
    params_notation: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=True, default=dict, server_default="{}"
    )
    config: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=True, default=dict, server_default="{}"
    )

    def __str__(self) -> str:
        return f"{self.link_type} {self.domain} {self.part}"

    def __repr__(self) -> str:
        return str(self)

    # def __dict__(self) -> dict:
    #     return {
    #         "link_type": self.link_type,
    #         "chamber": self.chamber,
    #         "domain": self.domain,
    #         "part": self.part,
    #         "params_notation": self.params_notation,
    #         "config": self.config,
    #     }


class ActivityKind(Base):
    id: Mapped[int_pk]
    name: Mapped[str]

    def __str__(self) -> str:
        return f"{self.name}"

    def __repr__(self) -> str:
        return str(self)

    # def __dict__(self) -> dict:
    #     return {
    #         "id": self.id,
    #         "name": self.name,
    #     }


class EventKind(Base):
    id: Mapped[int_pk]
    name: Mapped[str]

    def __str__(self) -> str:
        return f"{self.name}"

    def __repr__(self) -> str:
        return str(self)


class ChamberRole(Base):
    id: Mapped[int_pk]
    name: Mapped[str]

    def __str__(self) -> str:
        return f"{self.name}"

    def __repr__(self) -> str:
        return str(self)


class Activity(Base):
    id: Mapped[int_pk]
    link_os: Mapped[str_uniq_null_true]
    link_vk: Mapped[str_uniq_null_true]
    title: Mapped[str]
    kind: Mapped[int] = mapped_column(
        ForeignKey("activitykinds.id"), nullable=False, server_default=text("1")
    )
    event_kind: Mapped[int] = mapped_column(
        ForeignKey("eventkinds.id"), nullable=False, server_default=text("1")
    )
    chamber: Mapped[int] = mapped_column(
        ForeignKey("publicchambers.id"), nullable=False
    )
    chamber_role: Mapped[int] = mapped_column(
        ForeignKey("chamberroles.id"), nullable=False, server_default=text("1")
    )
    published_at: Mapped[date]
    entitis: Mapped[str]
    content: Mapped[str]
    summury: Mapped[str_null_true]
    verify: Mapped[bool] = mapped_column(
        nullable=False, default=bool, server_default=text("FALSE")
    )

    def __str__(self) -> str:
        return f"{self.title}"

    def __repr__(self) -> str:
        return str(self)


class MemberActivity(Base):
    id: Mapped[int_pk]
    member: Mapped[int] = mapped_column(ForeignKey("chambermembers.id"), nullable=False)
    acttivity: Mapped[int] = mapped_column(ForeignKey("activitys.id"), nullable=False)


class ActivityInMM(Base):
    id: Mapped[int_pk]
    acttivity: Mapped[int] = mapped_column(ForeignKey("activitys.id"), nullable=False)
    MMlink: Mapped[str_uniq]
    title: Mapped[str]
