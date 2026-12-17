from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from loguru import logger

from app.routers import auth, chat

frontend = Path(__file__).resolve().parent.parent / "frontend"
app = FastAPI(title="Hygge Home", description="Поддержка магазина освещения")
app.include_router(auth.router)
app.include_router(chat.router)
app.mount("/static", StaticFiles(directory=frontend))


@app.middleware("http")
async def log_request(request: Request, call_next) -> Response:
    try:
        response = await call_next(request)
    except Exception as error:
        logger.error("{} {} 500 {}", request.method, request.url.path, type(error).__name__)
        raise
    code = response.status_code
    logger.log("WARNING" if code >= 400 else "INFO", "{} {} {}", request.method, request.url.path, code)
    return response


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(frontend / "index.html")
