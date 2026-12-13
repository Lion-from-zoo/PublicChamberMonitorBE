import asyncio

from fastapi import APIRouter, Form

from src.parserManager.service import ParserManager
from src.utiles import jsn_respons_template

router = APIRouter(prefix="/parserManager", tags=["parserManager"])

PManager = ParserManager()
_parser_task: asyncio.Task | None = None
_search_task: asyncio.Task | None = None


@router.get("/")
async def control_panel():
    return {"message": "This is control panel"}


@router.post("/start_parse")
async def start_parser(
    chamber_id: int = Form(), dateFrom: str = Form(), dateTo: str = Form()
):
    if PManager.is_running():
        return jsn_respons_template(
            status_code=409, items={}, error="Парсер уже запущен"
        )  # {"message": "parser is running"}

    global _parser_task
    _parser_task = asyncio.create_task(PManager.run(chamber_id, dateFrom, dateTo))
    return jsn_respons_template(
        status_code=200, items={}, error=None
    )  #  {"message": "parser started"}


@router.post("/start_serach_in_MM")
async def start_search(event_id: int, from_date: str, to_date: str):
    if PManager.is_running():
        return jsn_respons_template(
            status_code=409, items={}, error="Поиск уже запущен"
        )  # {"message": "search is running"}

    global _search_task
    _search_task = asyncio.create_task(
        PManager.run_search_single(event_id, from_date, to_date)
    )
    return jsn_respons_template(
        status_code=200, items={}, error=None
    )  # {"message": "search started"}


@router.get("/status")
async def get_parser_status():
    status = PManager.get_status()
    return jsn_respons_template(
        status_code=200, items=status, error=None
    )  # {"message": f"parser status is {status}"}
