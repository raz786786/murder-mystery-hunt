from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import get_repo
from app.routers import admin_router, auth_router, game_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Initialize repository & ensure default Admin exists on startup
    get_repo()
    yield


app = FastAPI(
    title="Murder Mystery Society Hunt API",
    version="1.0.0",
    description="FastAPI backend for Hugging Face Spaces + Supabase",
    lifespan=lifespan,
)

allow_all = "*" in settings.ALLOWED_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if allow_all else settings.ALLOWED_ORIGINS,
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
    return {
        "status": "ok",
        "service": "murder-mystery-hunt-api",
        "storage_mode": "supabase" if settings.use_supabase else "demo_in_memory",
    }
