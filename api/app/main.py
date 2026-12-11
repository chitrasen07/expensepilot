from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import load_settings
from app.db import connect, disconnect, require_pool
from app.errors import ExpenseError
from app.mcp_server import mcp
from app.routes import router

settings = load_settings()
mcp_app = mcp.http_app(path="/mcp", transport="streamable-http")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await connect(settings.database_url)
    async with mcp_app.lifespan(_app):
        yield
    await disconnect()


app = FastAPI(title="ExpensePilot", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(router)


@app.exception_handler(ExpenseError)
async def expense_error(_request, exc: ExpenseError) -> JSONResponse:
    return JSONResponse({"detail": exc.message}, status_code=exc.status)


@app.get("/health")
async def health() -> dict:
    try:
        async with require_pool().acquire() as conn:
            await conn.fetchval("select 1")
    except Exception:
        return JSONResponse({"status": "unavailable"}, status_code=503)
    return {"status": "ok"}


app.mount("/", mcp_app)
