"""Runtime configuration. Every value can be overridden with an environment variable."""
from __future__ import annotations

import os
from pathlib import Path

try:  # optional .env support for local development
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:  # pragma: no cover
    pass

APP_DIR = Path(__file__).resolve().parent
API_DIR = APP_DIR.parent
REPO_DIR = API_DIR.parent
PROMPTS_DIR = REPO_DIR / "prompts"
FONTS_DIR = APP_DIR / "assets" / "fonts"


def _bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _default_database_url() -> str:
    # Vercel functions only have a writable /tmp; locally the DB lives next to the API.
    if os.getenv("VERCEL"):
        return "sqlite:////tmp/qualineer.db"
    return f"sqlite:///{(API_DIR / 'qualineer.db').as_posix()}"


class Settings:
    app_name = "Qualineer"
    version = "1.1.0"
    environment = os.getenv("QUALINEER_ENV", "development")
    database_url = os.getenv("DATABASE_URL") or _default_database_url()
    secret_key = os.getenv("QUALINEER_SECRET_KEY", "qualineer-local-development-pepper")
    cors_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:43154,http://127.0.0.1:43154").split(",") if o.strip()]

    # 3 MB: the upload travels base64-encoded inside a JSON request, and the platform caps requests at 4.5 MB
    max_upload_bytes = _int("MAX_UPLOAD_BYTES", 3 * 1024 * 1024)
    max_request_bytes = _int("MAX_REQUEST_BYTES", 9 * 1024 * 1024)
    max_rows = _int("MAX_ROWS", 20000)
    allowed_upload_ext = {".csv", ".tsv", ".txt", ".xlsx", ".json"}

    rate_limit_general = _int("RATE_LIMIT_GENERAL_PER_MIN", 240)
    rate_limit_heavy = _int("RATE_LIMIT_HEAVY_PER_MIN", 30)
    rate_limit_ai = _int("RATE_LIMIT_AI_PER_MIN", 10)

    # Optional AI assistance. Keys never leave the server.
    ai_enabled_flag = _bool("AI_ENABLED", False)
    anthropic_api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    anthropic_model = os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5").strip()
    mistral_api_key = os.getenv("MISTRAL_API_KEY", "").strip()
    mistral_model = os.getenv("MISTRAL_MODEL", "mistral-small-latest").strip()
    ai_timeout_s = _int("AI_TIMEOUT_SECONDS", 60)

    def __init__(self) -> None:
        raw = os.getenv("AI_PROVIDER", "").strip()
        if raw.lower() in ("anthropic", "claude", "mistral"):
            self.ai_provider = "anthropic" if raw.lower() in ("anthropic", "claude") else "mistral"
        elif raw and self.anthropic_api_key and not raw.startswith("sk-ant-"):
            # An explicit ANTHROPIC_API_KEY wins over an older key left in AI_PROVIDER.
            self.ai_provider = "anthropic"
        elif raw:
            # A key pasted into AI_PROVIDER: Anthropic keys start with "sk-ant-", anything else is taken as Mistral.
            self.ai_provider = "anthropic" if raw.startswith("sk-ant-") else "mistral"
            if self.ai_provider == "anthropic":
                self.anthropic_api_key = self.anthropic_api_key or raw
            else:
                self.mistral_api_key = self.mistral_api_key or raw
        else:
            self.ai_provider = "mistral" if self.mistral_api_key and not self.anthropic_api_key else "anthropic"

    @property
    def ai_key(self) -> str:
        return self.mistral_api_key if self.ai_provider == "mistral" else self.anthropic_api_key

    @property
    def ai_model(self) -> str:
        return self.mistral_model if self.ai_provider == "mistral" else self.anthropic_model

    @property
    def ai_enabled(self) -> bool:
        return self.ai_enabled_flag and bool(self.ai_key)


settings = Settings()
