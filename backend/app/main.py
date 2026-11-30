from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import get_repo
from app.routers import admin_router, auth_router, game_router

app = FastAPI(
    title="Murder Mystery Society Hunt API",
    version="1.0.0",
    description="FastAPI backend for Vercel + Supabase",
)

allow_all = "*" in settings.ALLOWED_ORIGINS
normalized_origins = [o.rstrip("/") for o in settings.ALLOWED_ORIGINS]
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if allow_all else normalized_origins,
    allow_origin_regex=None if allow_all else r"^https://murder-mystery-hunt.*\.vercel\.app$",
    allow_credentials=not allow_all,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
