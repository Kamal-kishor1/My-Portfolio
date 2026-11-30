import logging
import hashlib
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import configure_logging
from app.core.database import get_db
from app.core.rate_limit import get_client_ip, limiter
from app.routers.public import projects as public_projects
from app.routers.public import contact as public_contact
from app.routers.public import blog_posts as public_blog_posts
from app.routers.public import resume as public_resume
from app.routers.public import analytics as public_analytics
from app.routers.public import site as public_site
from app.routers.public import skills as public_skills
from app.routers.admin import auth as admin_auth
from app.routers.admin import projects as admin_projects
from app.routers.admin import blog_posts as admin_blog_posts
from app.routers.admin import resume_entries as admin_resume_entries
from app.routers.admin import contact_messages as admin_contact_messages
from app.routers.admin import media as admin_media
from app.routers.admin import seo_meta as admin_seo_meta
from app.routers.admin import audit_logs as admin_audit_logs
from app.routers.admin import site_settings as admin_site_settings
from app.routers.admin import skills as admin_skills
from app.routers.admin import overview as admin_overview
from app.routers.admin import client_diagnostics as admin_client_diagnostics

configure_logging()
logger = logging.getLogger("portfolio.http")
def warn_about_missing_production_email_configuration():
    if settings.environment.lower() in {"production", "prod"} and not settings.resend_api_key.get_secret_value():
        logger.warning(
            "RESEND_API_KEY is missing in production; contact notification emails will be skipped"
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    warn_about_missing_production_email_configuration()
    yield


app = FastAPI(title="Portfolio API", version="0.1.0", lifespan=lifespan)

_ETAG_PATHS = {
    "/api/projects/", "/api/skills/", "/api/blog-posts/", "/api/resume/",
    "/api/site-settings", "/api/site/homepage-photo",
}


@app.middleware("http")
async def public_content_etags(request: Request, call_next):
    response = await call_next(request)
    cacheable_path = (
        request.url.path in _ETAG_PATHS
        or request.url.path.startswith("/api/projects/")
        or request.url.path.startswith("/api/blog-posts/")
    )
    if request.method != "GET" or not cacheable_path or response.status_code != 200:
        return response

    body = b"".join([chunk async for chunk in response.body_iterator])
    etag = f'"{hashlib.sha256(body).hexdigest()}"'
    headers = dict(response.headers)
    headers.pop("content-length", None)
    headers["ETag"] = etag
    headers["Cache-Control"] = "public, max-age=0, must-revalidate"
    if etag in {token.strip() for token in request.headers.get("if-none-match", "").split(",")} or "*" in request.headers.get("if-none-match", ""):
        headers.pop("content-length", None)
        return Response(status_code=304, headers=headers)
    return Response(content=body, status_code=200, headers=headers, media_type=response.media_type)


@app.middleware("http")
async def request_logging(request: Request, call_next):
    started = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        logger.info(
            "http_request",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": status_code,
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                "client_ip": get_client_ip(request),
            },
        )


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    if request.url.path == "/api/resume/preview":
        if "X-Frame-Options" in response.headers:
            del response.headers["X-Frame-Options"]
        origins = " ".join(settings.cors_origin_list)
        response.headers["Content-Security-Policy"] = f"frame-ancestors 'self' {origins}"
    else:
        response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if settings.environment.lower() in {"production", "prod"}:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
    return response

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS: configured via the comma-separated ALLOWED_ORIGINS environment variable.
# credentials=True is required so the httpOnly refresh-token cookie is sent.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
    expose_headers=["ETag"],
    max_age=600,
)

# Public routes (unauthenticated, read published content only)
app.include_router(public_projects.router)
app.include_router(public_contact.router)
app.include_router(public_blog_posts.router)
app.include_router(public_resume.router)
app.include_router(public_analytics.router)
app.include_router(public_site.router)
app.include_router(public_skills.router)

# Admin routes (JWT-protected, mounted under /api to avoid route collision with frontend UI)
app.include_router(admin_auth.router, prefix="/api")
app.include_router(admin_projects.router, prefix="/api")
app.include_router(admin_blog_posts.router, prefix="/api")
app.include_router(admin_resume_entries.router, prefix="/api")
app.include_router(admin_contact_messages.router, prefix="/api")
app.include_router(admin_media.router, prefix="/api")
app.include_router(admin_seo_meta.router, prefix="/api")
app.include_router(admin_audit_logs.router, prefix="/api")
app.include_router(admin_site_settings.router, prefix="/api")
app.include_router(admin_skills.router, prefix="/api")
app.include_router(admin_overview.router, prefix="/api")
app.include_router(admin_client_diagnostics.router, prefix="/api")


@app.get("/health")
@limiter.limit("30/minute")
def health_check(request: Request, db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {
            "status": "ok",
            "database": "connected",
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
    except Exception:
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "database": "unreachable",
                "checked_at": datetime.now(timezone.utc).isoformat(),
            },
        )


@app.get("/live")
def liveness():
    return {"status": "alive"}


@app.get("/ready")
def readiness(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ready"}
