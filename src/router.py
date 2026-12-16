import datetime

from fastapi import APIRouter, Depends, Form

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


@router.get("/events/latest", summary="Получить последние активности")
async def get_events_latest(
    limit: int,
):
    try:
        # valid_status, msg = request_body.validate()
        # if not valid_status:
        #     return jsn_respons_template(status_code=400, items=None, error=msg)
        rb_d = {}
        print(rb_d)
        page = 1
        pageSize = limit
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
        report_now, report_prev = await report_create(rb_d)
        return jsn_respons_template(
            status_code=200, items={"now": report_now, "prev": report_prev}, error=None
        )
    except Exception as e:
        return jsn_respons_template(status_code=500, items=None, error=str(e))


@router.post("/admin/events", summary="Получить активности")
async def post_create_new_record_activity(
    title: str = Form(),
    summary: str = Form(),
    content: str = Form(),
    chamber: int = Form(),
    kind: int = Form(),
    eventKind: int = Form(),
    chamberRole: int = Form(),
    date: str = Form(),
    linkOs: str = Form(),
    linkVk: str = Form(),
):
    try:
        rb = RBActivity(
            link_os=linkOs,
            link_vk=linkVk,
            title=title,
            summury=summary,
            chamber=chamber,
            chamber_role=chamberRole,
            published_at=datetime.datetime.strptime(date, "%Y-%m-%d").date(),
            content=content,
            kind=kind,
            event_kind=eventKind,
            entitis="",
        )
        rb_d = rb.to_dict()
        record = await ActivityDAO.add(**rb_d)
        results = {"id": record.id, "verify": record.verify}
        return jsn_respons_template(status_code=201, items=results, error=None)
    except Exception as e:
        return jsn_respons_template(status_code=500, items=None, error=str(e))


@router.put("/admin/events/{id}", summary="Обновить активность")
async def put_update_record_activity(
    id: int,
    title: str = Form(default=None),
    summary: str = Form(default=None),
    content: str = Form(default=None),
    chamber: int = Form(default=None),
    kind: int = Form(default=None),
    eventKind: int = Form(default=None),
    chamberRole: int = Form(default=None),
    date: str = Form(default=None),
    linkOs: str = Form(default=None),
    linkVk: str = Form(default=None),
):
    try:
        date_date = (
            datetime.datetime.strptime(date, "%Y-%m-%d").date() if date else None
        )
        rb = RBActivity(
            link_os=linkOs,
            link_vk=linkVk,
            title=title,
            summury=summary,
            chamber=chamber,
            chamber_role=chamberRole,
            published_at=date_date,
            content=content,
            kind=kind,
            event_kind=eventKind,
            entitis=None,
        )
        rb_d = rb.to_dict()
        print(id, rb_d)
        record = await ActivityDAO.update({"id": id}, **rb_d)
        print(record)
        new_record = await ActivityDAO.find_one_or_none_by_id(id)
        results = activity_to_dict([new_record])
        return jsn_respons_template(status_code=200, items=results, error=None)
    except Exception as e:
        return jsn_respons_template(status_code=500, items=None, error=str(e))


@router.delete("/admin/events/", summary="Удалить активность")
async def delete_record_activity(
    id: int = Form(),
):
    try:
        record = await ActivityDAO.delete(id)
        results = {"id": id}
        return jsn_respons_template(status_code=200, items=results, error=None)
    except Exception as e:
        return jsn_respons_template(status_code=500, items=None, error=str(e))


@router.patch("/admin/events/{id}/verify", summary="Отметить проверенной")
async def pathc_record_activity_verify(
    id: int,
):
    try:
        rb_d = {"verify": True}
        record = await ActivityDAO.update({"id": id}, **rb_d)
        new_record = await ActivityDAO.find_one_or_none_by_id(id)
        results = activity_to_dict([new_record])
        return jsn_respons_template(status_code=200, items=results, error=None)
    except Exception as e:
        return jsn_respons_template(status_code=500, items=None, error=str(e))
