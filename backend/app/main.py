"""FastAPI Main Application — Mekong Pavilion Venues EMRS."""

from contextlib import asynccontextmanager
from datetime import datetime, timezone
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.v1 import admin_iam, auth, billing, bookings, dashboard, extensions, operations, public
from app.core.config import settings
from app.core.database import AsyncSessionLocal, Base, engine
from app.core.exceptions import AppError
from app.services.seed import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:
        await seed_database(session)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


_PUBLIC_RATE_BUCKETS: dict[str, list[float]] = {}


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    # SEC-13 sliding-window rate limit on public write routes (60 req/min per IP)
    if request.method == "POST" and request.url.path.startswith("/api/v1/public/"):
        ip = request.client.host if request.client else "local"
        now_ts = datetime.now(timezone.utc).timestamp()
        bucket = [t for t in _PUBLIC_RATE_BUCKETS.get(ip, []) if now_ts - t < 60.0]
        if len(bucket) >= 60:
            return JSONResponse(
                status_code=429,
                content={"error": {"code": "RATE_LIMITED", "message": "Too many requests; please wait a moment."}},
            )
        bucket.append(now_ts)
        _PUBLIC_RATE_BUCKETS[ip] = bucket

    corr_id = request.headers.get("X-Correlation-ID", uuid.uuid4().hex[:16])
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = corr_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if not request.url.path.startswith("/api/v1/public"):
        response.headers["X-Frame-Options"] = "DENY"
    return response


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    payload = exc.detail if isinstance(exc.detail, dict) else {"error": {"code": "ERROR", "message": str(exc.detail)}}
    payload.setdefault("error", {})["correlation_id"] = uuid.uuid4().hex[:12]
    return JSONResponse(status_code=exc.status_code, content=payload)


@app.get("/health/live")
@app.get("/api/v1/health/live")
async def health_live():
    return {"status": "live", "service": "emrs-backend", "time": datetime.now(timezone.utc).isoformat()}


@app.get("/health/ready")
@app.get("/api/v1/health/ready")
async def health_ready():
    db_ok = False
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
            db_ok = True
    except Exception:
        db_ok = False

    if not db_ok:
        return JSONResponse(status_code=503, content={"status": "unready", "database": "down"})
    return {
        "status": "ready",
        "database": "up",
        "timezone": settings.TIMEZONE,
        "khqr_mode": settings.KHQR_MODE,
    }


prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(dashboard.router, prefix=prefix)
app.include_router(public.router, prefix=prefix)
app.include_router(bookings.router, prefix=prefix)
app.include_router(operations.router, prefix=prefix)
app.include_router(billing.router, prefix=prefix)
app.include_router(admin_iam.router, prefix=prefix)
app.include_router(extensions.router, prefix=prefix)
