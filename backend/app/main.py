import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import logging
import uuid
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import auth, dashboard, messaging as messaging_router, notifications, settings as settings_router, users
# __MODULE_ROUTER_IMPORTS__  (add: from app.api.v1 import customers, invoices, ...)
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal, Base, engine
from app.core.exceptions import AppException
from app.services.backups import check_backups
from app.services.messaging import run_messaging
from app.services.seed import seed_initial_data
from app.services.storage_service import visitor_address
import app.models  # noqa: F401  (registers every table on Base.metadata)

settings = get_settings()
logger = logging.getLogger("app.worker")


async def _housekeeping_loop() -> None:
    """Periodic background jobs (reminders, overdue checks, notification sweeps).

    Put SRS 'System job' workflows here (e.g. WF "After-Service reminders"). Keep each job
    idempotent and record a BackgroundJobRun row.
    """
    interval = max(30, int(settings.HOUSEKEEPING_INTERVAL_SECONDS))
    try:
        await asyncio.sleep(5)
        while True:
            try:
                async with AsyncSessionLocal() as db:
                    await check_backups(db, datetime.now(timezone.utc))
                    # __HOUSEKEEPING_JOBS__
            except Exception as exc:  # pragma: no cover
                logger.warning("Background housekeeping iteration failed: %s", exc)
            await asyncio.sleep(interval)
    except asyncio.CancelledError:
        return


async def _messaging_loop() -> None:
    """Sends staff alerts to the channels switched on in Settings > Messaging."""
    try:
        while True:
            await asyncio.sleep(max(5, settings.MESSAGING_INTERVAL_SECONDS))
            try:
                await run_messaging(AsyncSessionLocal)
            except Exception as exc:  # pragma: no cover
                logger.warning("Sending alerts failed: %s", type(exc).__name__)
    except asyncio.CancelledError:
        return


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Dev convenience: create tables on start-up. Production schema changes go through Alembic.
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as db:
        await seed_initial_data(db)

    workers: list[asyncio.Task] = []
    if settings.ENABLE_BACKGROUND_WORKER and settings.ENVIRONMENT != "test":
        workers = [asyncio.create_task(_housekeeping_loop()), asyncio.create_task(_messaging_loop())]
    try:
        yield
    finally:
        for task in workers:
            task.cancel()
        await asyncio.gather(*workers, return_exceptions=True)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    docs_url="/docs",
    lifespan=lifespan,
)

@app.middleware("http")
async def remember_visitor_address(request: Request, call_next):
    # Only nginx sets this header; without it (local development) stored files come from the API
    scheme = request.headers.get("X-Forwarded-Proto")
    if scheme in ("http", "https"):
        visitor_address.set(f"{scheme}://{request.headers.get('host', '')}")
    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_request_id_header(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = req_id
    return response


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(status_code=exc.status_code, content=exc.detail)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errs = [
        {
            "field": ".".join(str(x) for x in e.get("loc", [])),
            "message_en": e.get("msg", "Invalid input"),
            "message_km": "ទិន្នន័យបញ្ចូលមិនត្រឹមត្រូវ",
        }
        for e in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"success": False, "error": {"code": "ERR_VALIDATION_FAILED", "message": "Input validation failed", "details": errs}},
    )


@app.get("/health/live")
async def health_live():
    return {"status": "live", "service": "mbl-backend"}


@app.get("/health/ready")
async def health_ready():
    return {"status": "ready", "version": settings.APP_VERSION}


api_routers = [
    auth.router,
    users.router,
    dashboard.router,
    notifications.router,
    settings_router.router,
    messaging_router.router,
    # __MODULE_ROUTERS__
]
for r in api_routers:
    app.include_router(r, prefix=settings.API_V1_PREFIX)
