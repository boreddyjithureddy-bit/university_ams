import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError, OperationalError

from app.api import actions, admin, auth, files, records
from app.core.config import settings
from app.db.session import SessionLocal
from app.services.lifecycle import scan_notifications

log = logging.getLogger("ams")


def _scan_once():
    with SessionLocal() as db:
        scan_notifications(db)
        db.commit()


async def _daily_scan():
    while True:
        await asyncio.sleep(60)
        try:
            await asyncio.to_thread(_scan_once)
        except Exception:
            log.exception("Scheduled notification scan failed")
        await asyncio.sleep(24 * 3600)


@asynccontextmanager
async def lifespan(_: FastAPI):
    task = asyncio.create_task(_daily_scan())
    yield
    task.cancel()


app = FastAPI(title=settings.app_name, version="1.0.0", description="University Administration Management System", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
                   allow_headers=["Authorization", "Content-Type"])


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(IntegrityError)
def integrity_error(_: Request, __: IntegrityError):
    return JSONResponse({"detail": "The change conflicts with existing records"}, status_code=409)


@app.exception_handler(OperationalError)
def database_down(_: Request, exc: OperationalError):
    log.error("Database error: %s", exc)
    return JSONResponse({"detail": "The database is unavailable"}, status_code=503)


@app.get("/api/health", tags=["System"])
def health():
    return {"status": "ok"}


# Specific actions are registered before the generic record routes so their paths win.
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(files.router)
app.include_router(actions.router)
for router in records.build_routers():
    app.include_router(router)

frontend = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
