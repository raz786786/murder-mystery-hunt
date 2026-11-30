from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import get_repo
from app.routers import admin_router, auth_router, game_router

app = FastAPI(
    title="Murder Mystery Society Hunt API",
    version="1.1.0",
    description="FastAPI backend for Vercel + Supabase",
    docs_url=None if settings.use_supabase else "/docs",
    redoc_url=None if settings.use_supabase else "/redoc",
)

allow_all = "*" in settings.ALLOWED_ORIGINS
normalized_origins = [o.rstrip("/") for o in settings.ALLOWED_ORIGINS]
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if allow_all else normalized_origins,
    allow_origin_regex=None if allow_all else r"^https://murder-mystery-hunt.*\.vercel\.app$",
    allow_credentials=not allow_all,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
)


@app.middleware("http")
async def security_headers_and_csrf_middleware(request: Request, call_next):
    # CSRF defense-in-depth: browser state-changing requests with Origin must include custom header
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and request.headers.get("origin"):
        if request.headers.get("x-requested-with") != "XMLHttpRequest":
            return JSONResponse(
                status_code=403,
                content={"detail": "CSRF check failed: missing X-Requested-With header."},
            )

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
    response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains; preload"
    return response

app.include_router(auth_router.router)
app.include_router(game_router.router)
app.include_router(admin_router.router)


@app.get("/")
@app.get("/health")
def health_check():
    storage_mode = "supabase" if settings.use_supabase else "demo_in_memory"
    result = {
        "status": "ok",
        "service": "murder-mystery-hunt-api",
        "storage_mode": storage_mode,
    }
    if settings.use_supabase:
        try:
            repo = get_repo()
            repo.get_event_settings()
            result["supabase_connected"] = True
        except Exception as exc:
            result["supabase_connected"] = False
            result["supabase_error"] = str(exc)
    return result
