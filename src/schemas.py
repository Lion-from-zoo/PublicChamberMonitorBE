from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class SBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class SDistrict(SBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class SPublicChamber(SBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str = Field(
        ..., min_length=1, max_length=100, description="Полное название палаты"
    )
    short_name: str = Field(
        ..., min_length=1, max_length=50, description="Короткое название палаты"
    )
    district: int = Field(..., description="ID округа")
    special_notes: str | None = Field(
        None, min_length=1, max_length=500, description="Пометки"
    )


class SChamberOfficialLink(SBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    chamber: int = Field(..., description="id палаты")
    domain: str = Field(..., description="Домейн")
    part: str | None = Field(..., description="Раздел")
    link_type: int = Field(..., description="id типа ссылки")
    params_notation: dict | None = Field(..., description="Параметры запроса")
    config: dict | None = Field(..., description="Параметры парсинга")


class SChamberMember(SBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    first_name: str = Field(..., min_length=1, max_length=100, description="Имя")
    last_name: str = Field(..., min_length=1, max_length=100, description="Фамилия")
    surname: str | None = Field(
        ..., min_length=1, max_length=100, description="Отчество"
    )
    vk_page: str | None = Field(
        ..., min_length=1, max_length=500, description="Страница ВК"
    )
    ok_page: str | None = Field(
        ..., min_length=1, max_length=500, description="Страница ОК"
    )
    chamber: int = Field(..., description="id палаты")


class SActivity(SBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    link_os: str | None
    link_vk: str | None
    title: str | None
    kind: int | None
    event_kind: int | None
    chamber: int | None
    chamber_role: int | None
    published_at: date | None
    entitis: str | None
    content: str | None
    summury: str | None


class SActivityAdd(SBase):
    link_os: str | None
    link_vk: str | None
    title: str | None
    kind: int | None
    event_kind: int | None
    chamber: int | None
    chamber_role: int | None
    published_at: date | None
    entitis: str | None
    content: str | None
    summury: str | None
