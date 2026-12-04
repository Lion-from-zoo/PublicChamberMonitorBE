import asyncio

from fastapi import APIRouter

from src.parserManager.service import ParserManager

router = APIRouter(prefix="/parserManager", tags=["parserManager"])

PManager = ParserManager()
_parser_task: asyncio.Task | None = None
_search_task: asyncio.Task | None = None


@router.get("/")
async def control_panel():
    return {"message": "This is control panel"}


@router.post("/start_parse")
async def start_parser(chamber_id: int, dateFrom: str, dateTo: str):
    if PManager.is_running():
        return {"message": "parser is running"}

    global _parser_task
    _parser_task = asyncio.create_task(PManager.run(chamber_id, dateFrom, dateTo))
    return {"message": "parser started"}


@router.post("/start_serach_in_MM")
async def start_search(event_id: int, from_date: str, to_date: str):
    if PManager.is_running():
        return {"message": "search is running"}

    global _search_task
    _search_task = asyncio.create_task(
        PManager.run_search_single(event_id, from_date, to_date)
    )
    return {"message": "search started"}


@router.get("/status")
async def get_parser_status():
    status = PManager.get_status()
    return {"message": f"parser status is {status}"}


@router.get("/data")
async def get_data():
    data = PManager.get_data()
    return {"data": data}


@router.get("/pairs")
async def get_pairs():
    data = PManager.get_pairs()
    return {"pairs": data}
