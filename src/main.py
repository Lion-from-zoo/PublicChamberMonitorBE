from fastapi import FastAPI

from src.parserManager.router import router as parser_manager_router
from src.router import router as api_router

app = FastAPI(title="Наблюдатель за общественными палатами")

app.include_router(parser_manager_router)
app.include_router(api_router)


@app.get("/")
async def root():
    return {"message": "Hello World!"}
