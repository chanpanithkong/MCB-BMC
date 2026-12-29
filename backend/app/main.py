import asyncio
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

import app.models  # noqa: F401  (registers every table on Base.metadata)
import app.resources  # noqa: F401  (registers every resource)
from app.api.v1 import auth, dashboard, extras, intake, messaging as messaging_router, notifications, papers, settings as settings_router
# __MODULE_ROUTER_IMPORTS__  (most modules need none: a Resource in app/resources gives the endpoints)
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal, Base, engine
from app.core.exceptions import AppException
from app.services import housekeeping as jobs
from app.services.common import request_id
from app.services.engine import RESOURCES, build_router, lookups
from app.services.messaging import run_messaging
from app.services.seed import seed_initial_data
from app.services.storage_service import visitor_address
from app.services.upgrade import upgrade

settings = get_settings()
logger = logging.getLogger("app.worker")


async def _housekeeping_loop() -> None:
    try:
        await asyncio.sleep(5)
        while True:
            try:
                await jobs.housekeeping()
                # __HOUSEKEEPING_JOBS__  (add them in services/housekeeping.py, one pass per authority)
            except Exception as exc:  # pragma: no cover
                logger.warning("Background housekeeping iteration failed: %s", exc)
            await asyncio.sleep(max(30, int(settings.HOUSEKEEPING_INTERVAL_SECONDS)))
    except asyncio.CancelledError:
        return


async def _messaging_loop() -> None:
    """Sends staff alerts to the channels switched on in Settings > Messaging."""
    try:
        while True:
            await asyncio.sleep(max(5, settings.MESSAGING_INTERVAL_SECONDS))
            try:
                await run_messaging()
            except Exception as exc:  # pragma: no cover
                logger.warning("Sending alerts failed: %s", type(exc).__name__)
    except asyncio.CancelledError:
        return


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not settings.TABLES_READY:       # in Docker app/prepare_db.py has made them before, as the owner
        async with engine.begin() as conn:
            await conn.run_sync(upgrade)
            await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as db:
        await seed_initial_data(db)
    await jobs.before_opening()

    workers: list[asyncio.Task] = []
    if settings.ENABLE_BACKGROUND_WORKER and settings.ENVIRONMENT != "test":
        workers = [asyncio.create_task(_housekeeping_loop()), asyncio.create_task(_messaging_loop())]
    try:
        yield
    finally:
        for task in workers:
            task.cancel()
        await asyncio.gather(*workers, return_exceptions=True)


app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION, openapi_url=f"{settings.API_V1_PREFIX}/openapi.json", docs_url="/docs", lifespan=lifespan)

app.add_middleware(CORSMiddleware, allow_origins=settings.CORS_ORIGINS, allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
                   allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-CSRF-Token", "X-Request-ID"], max_age=600)


@app.middleware("http")
async def remember_request(request: Request, call_next):
    # Only nginx sets this header; without it (local development) stored files come from the API
    scheme = request.headers.get("X-Forwarded-Proto")
    if scheme in ("http", "https"):
        visitor_address.set(f"{scheme}://{request.headers.get('host', '')}")
    try:
        ref = str(uuid.UUID(request.headers.get("X-Request-ID", "")))
    except ValueError:
        ref = str(uuid.uuid4())
    request_id.set(ref)       # the same number is in the answer, in the events and in the error text
    response = await call_next(request)
    response.headers["X-Request-ID"] = ref
    if request.url.path.startswith(settings.API_V1_PREFIX):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(status_code=exc.status_code, content={**exc.detail, "request_id": request_id.get()})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # What was typed is not repeated: it could be a password or an identity number
    errs = [{"field": ".".join(str(x) for x in e.get("loc", []) if x not in ("body", "query", "parameters")), "message_en": e.get("msg", "Invalid input"), "message_km": "ទិន្នន័យបញ្ចូលមិនត្រឹមត្រូវ"} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"success": False, "error": {"code": "ERR_VALIDATION_FAILED", "message": "Input validation failed", "message_km": "ទិន្នន័យបញ្ចូលមិនត្រឹមត្រូវ", "details": errs}, "request_id": request_id.get()})


@app.get("/health/live")
async def health_live():
    return {"status": "live", "service": "mbl-backend"}


@app.get("/health/ready")
async def health_ready():
    try:
        async with engine.connect() as conn:
            await conn.execute(text("select 1"))
    except Exception:
        return JSONResponse(status_code=503, content={"status": "database not reachable"})
    return {"status": "ready", "version": settings.APP_VERSION}


api_routers = [
    auth.router,
    auth.session_paths,
    extras.router,        # before the resources: /policy-versions/resolve is no id
    intake.router,
    papers.router,
    dashboard.router,
    notifications.router,
    settings_router.router,
    messaging_router.router,
    lookups,
    # __MODULE_ROUTERS__
    *[build_router(r) for r in RESOURCES.values()],
]
for r in api_routers:
    app.include_router(r, prefix=settings.API_V1_PREFIX)
