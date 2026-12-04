from fastapi import APIRouter, Depends

from src.dao import (
    ActivityDAO,
    ChamberMemberDAO,
    ChamberOfficialLinkDAO,
    DistrictDAO,
    PublicChamberDAO,
)
from src.rb import (
    RBActivity,
    RBChamberMember,
    RBChamberOfficialLink,
    RBDistrict,
    RBPublicChamber,
)
from src.schemas import (
    SActivity,
    SChamberMember,
    SChamberOfficialLink,
    SDistrict,
    SPublicChamber,
)

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/", summary="")
async def get_nothing():
    return


@router.get("/districts", summary="Получить всех округа")
async def get_all_districts() -> list[SDistrict]:
    return await DistrictDAO.get_all()  # pyright: ignore[reportReturnType]


@router.get("/districts/find_all", summary="Найти все округа")
async def find_all_districts(request_body: RBDistrict = Depends()) -> list[SDistrict]:  # noqa: B008
    return await DistrictDAO.find_all(**request_body.to_dict())  # pyright: ignore[reportReturnType]


@router.get("/districts/{id}", summary="Получить один округ")
async def get_one_district_by_id(district_id: int) -> SDistrict | None:
    return await DistrictDAO.find_one_or_none_by_id(district_id)  # pyright: ignore[reportReturnType]


@router.get("/chambers", summary="Получить всех палаты")
async def get_all_chambers() -> list[SPublicChamber]:
    return await PublicChamberDAO.get_all()  # pyright: ignore[reportReturnType]


@router.get("/chambers/find_all", summary="Найти все палаты")
async def find_all_chambers(
    request_body: RBPublicChamber = Depends(),  # noqa: B008
) -> list[SPublicChamber]:
    return await PublicChamberDAO.find_all(**request_body.to_dict())  # pyright: ignore[reportReturnType]


@router.get("/chambers/{id}", summary="Получить одину палату")
async def get_one_chamber_by_id(chamber_id: int) -> SPublicChamber | None:
    return await PublicChamberDAO.find_one_or_none_by_id(chamber_id)  # pyright: ignore[reportReturnType]


@router.get("/officialLinks/find_all", summary="Найти все ресурсы для парсинга")
async def find_all_official_links(
    request_body: RBChamberOfficialLink = Depends(),  # noqa: B008
) -> list[SChamberOfficialLink]:
    return await ChamberOfficialLinkDAO.find_all(**request_body.to_dict())  # pyright: ignore[reportReturnType]


@router.get("/chambermembers/find_all", summary="Найти всех членов палаты")
async def find_all_chamber_members(
    request_body: RBChamberMember = Depends(),  # noqa: B008
) -> list[SChamberMember]:
    return await ChamberMemberDAO.find_all(**request_body.to_dict())  # pyright: ignore[reportReturnType]


@router.get("/activitis/find_all", summary="Найти все активности")
async def find_all_activitis(
    request_body: RBActivity = Depends(),  # noqa: B008
) -> list[SActivity]:
    return await ActivityDAO.find_all(**request_body.to_dict())  # pyright: ignore[reportReturnType]
