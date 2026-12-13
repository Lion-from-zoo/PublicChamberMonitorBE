from fastapi import APIRouter, Depends

from src.dao import (
    ActivityDAO,
    ActivityKindDAO,
    ChamberMemberDAO,
    ChamberOfficialLinkDAO,
    ChamberRoleDAO,
    DistrictDAO,
    EventKindDAO,
    PublicChamberDAO,
)
from src.rb import (
    RBActivity,
    RBActivityPaginatedSorted,
    RBChamberMember,
    RBChamberOfficialLink,
    RBDistrict,
    RBMakeReport,
    RBPublicChamber,
)
from src.reportMaker.service import report_create
from src.schemas import (
    SActivity,
    SChamberMember,
    SChamberOfficialLink,
    SDistrict,
    SPublicChamber,
)
from src.utiles import (
    activity_to_dict,
    chamberMember_to_dict,
    jsn_respons_template,
    kind_and_role_to_dict,
    publicChamber_to_dict,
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


@router.get("/dictionaries", summary="Получить справочники")
async def get_dictionaries():

    try:
        kinds = await ActivityKindDAO.get_all()
        event_kinds = await EventKindDAO.get_all()
        chamber_roles = await ChamberRoleDAO.get_all()
        chambers = await PublicChamberDAO.get_all()
        members = await ChamberMemberDAO.get_all()
        kinds_d = kind_and_role_to_dict(kinds)
        event_kinds_d = kind_and_role_to_dict(event_kinds)
        chamber_roles_d = kind_and_role_to_dict(chamber_roles)
        members_d = chamberMember_to_dict(members)
        chambers_d = publicChamber_to_dict(chambers)
        return jsn_respons_template(
            status_code=200,
            items={
                "kinds": kinds_d,
                "eventKinds": event_kinds_d,
                "chamberRoles": chamber_roles_d,
                "chambers": chambers_d,
                "members": members_d,
            },
            error=None,
        )
    except Exception as e:
        return jsn_respons_template(status_code=500, items=None, error=str(e))


@router.get("/events", summary="Получить активности")
async def get_events_paginated_sorted(
    request_body: RBActivityPaginatedSorted = Depends(),
):
    try:
        valid_status, msg = request_body.validate()
        if not valid_status:
            return jsn_respons_template(status_code=400, items=None, error=msg)
        rb_d = request_body.to_dict()
        print(rb_d)
        page = rb_d.pop("page", None)
        pageSize = rb_d.pop("pageSize", None)
        q = rb_d.pop("q", None)
        dateFrom = rb_d.pop("dateFrom", None)
        dateTo = rb_d.pop("dateTo", None)
        sort_mode = rb_d.pop("sort", "date_desc")
        results = await ActivityDAO.find_sort(
            rb_d, q, dateFrom, dateTo, page, pageSize, sort_mode
        )
        results["items"] = activity_to_dict(results["items"])
        if results["total"] == 0:
            return jsn_respons_template(
                status_code=404, items=None, error="Результатов не найдено"
            )
        return jsn_respons_template(status_code=200, items=results, error=None)
    except Exception as e:
        return jsn_respons_template(status_code=500, items=None, error=str(e))


@router.get("/events/", summary="Получить активность по id")
async def get_event_by_id(id: int) -> SActivity:
    try:
        result = await ActivityDAO.find_one_or_none_by_id(id)
        if result:
            result = activity_to_dict([result])
        else:
            return jsn_respons_template(
                status_code=404, items=None, error=f"Паалта с id={id} не найдена"
            )
        return jsn_respons_template(status_code=200, items=result, error=None)
    except Exception as e:
        return jsn_respons_template(status_code=500, items=None, error=str(e))


@router.get("/stats", summary="Получить статистику")
async def get_stats():
    try:
        chambers_ids = [27]
        stats = await ActivityDAO.get_stats(chambers_ids)
        return jsn_respons_template(status_code=200, items=stats, error=None)
    except Exception as e:
        return jsn_respons_template(status_code=500, items=None, error=str(e))


@router.get("/reports/create/", summary="Составить отчет")
async def create_report(rb: RBMakeReport = Depends()):
    try:
        valid_status, msg = rb.validate()
        if not valid_status:
            return jsn_respons_template(status_code=400, items=None, error=msg)

        rb_d = rb.to_dict()
        result = await report_create(rb_d)
        return jsn_respons_template(status_code=200, items=result, error=None)
    except Exception as e:
        return jsn_respons_template(status_code=500, items=None, error=str(e))
