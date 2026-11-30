import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "").strip()
    SUPABASE_SERVICE_KEY: str = os.getenv("SUPABASE_SERVICE_KEY", "").strip()
    DEMO_MODE: bool = os.getenv("DEMO_MODE", "true").lower() in ("1", "true", "yes")
    JWT_SECRET: str = os.getenv("JWT_SECRET", "murder-mystery-dev-secret-change-in-prod").strip()
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_HOURS: int = 12
    ADMIN_USERNAME: str = os.getenv("ADMIN_USERNAME", "admin").strip()
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "crimson-admin-2026").strip()
    ADMIN_MFA_CODE: str = os.getenv("ADMIN_MFA_CODE", "").strip()  # Optional 2nd factor for Admin login
    ALLOWED_ORIGINS: list[str] = [
        o.strip()
        for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,*").split(",")
        if o.strip()
    ]

    @property
    def use_supabase(self) -> bool:
        return (not self.DEMO_MODE) and bool(self.SUPABASE_URL) and bool(self.SUPABASE_SERVICE_KEY)


settings = Settings()
