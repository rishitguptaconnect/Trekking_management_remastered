import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
load_dotenv(ENV_PATH)


def normalize_database_url(url: str) -> str:
    """Normalize Postgres scheme prefixes to SQLAlchemy's psycopg v3 driver."""
    cleaned = (url or "").strip()
    if not cleaned:
        return ""
    if cleaned.startswith("postgresql+psycopg://"):
        return cleaned
    if cleaned.startswith("postgres://"):
        return "postgresql+psycopg://" + cleaned[len("postgres://"):]
    if cleaned.startswith("postgresql://"):
        return "postgresql+psycopg://" + cleaned[len("postgresql://"):]
    return cleaned


def parse_cors_origins(raw: str) -> list[str]:
    """Parse a comma-separated CORS origins string into a clean list."""
    return [origin.strip() for origin in (raw or "").split(",") if origin.strip()]


def _resolve_redis_url(primary_keys: tuple[str, ...], default: str) -> str:
    """Resolve a Redis URL checking explicit keys first, then prefixed *_REDIS_URL/*_KV_URL vars."""
    for key in primary_keys:
        val = (os.getenv(key) or "").strip()
        if val:
            return val
    for key in sorted(os.environ):
        if key.endswith("_REDIS_URL") or key.endswith("_KV_URL"):
            val = (os.environ.get(key) or "").strip()
            if val:
                return val
    return (default or "").strip()


def resolve_exports_dir(raw: str) -> str:
    """Resolve exports directory relative to backend/ when not already absolute."""
    cleaned = (raw or "exports").strip() or "exports"
    path = Path(cleaned)
    if not path.is_absolute():
        path = BASE_DIR / path
    return str(path.resolve())


def _is_placeholder(val: str, min_length: int = 0) -> bool:
    cleaned = (val or "").strip()
    if not cleaned:
        return True
    if min_length and len(cleaned) < min_length:
        return True
    lowered = cleaned.lower()
    placeholder_tokens = (
        "replace-with",
        "changeme",
        "change-me",
        "placeholder",
        "your-",
        "dev-secret",
        "example",
    )
    return any(token in lowered for token in placeholder_tokens)


def validate_production_config(config) -> None:
    """Fail fast on missing DB URI, or weak/placeholder/SQLite config in production."""
    db_uri = (config.get("SQLALCHEMY_DATABASE_URI") or "").strip()
    if not db_uri:
        raise RuntimeError(
            "DATABASE_URL is required. Configure it in backend/.env or environment variables."
        )

    env = (config.get("FLASK_ENV") or os.getenv("FLASK_ENV", "development")).strip().lower()
    if env != "production":
        return

    secret_key = (config.get("SECRET_KEY") or "").strip()
    if _is_placeholder(secret_key, min_length=16):
        raise RuntimeError(
            "SECRET_KEY is missing, too short, or still uses a placeholder in production."
        )

    jwt_secret_key = (config.get("JWT_SECRET_KEY") or "").strip()
    if _is_placeholder(jwt_secret_key, min_length=16):
        raise RuntimeError(
            "JWT_SECRET_KEY is missing, too short, or still uses a placeholder in production."
        )

    if _is_placeholder(db_uri) or "sqlite" in db_uri.lower():
        raise RuntimeError(
            "DATABASE_URL must be a non-placeholder PostgreSQL URI in production."
        )


class Config:
    IS_VERCEL = os.getenv("VERCEL") == "1"
    FLASK_ENV = os.getenv("FLASK_ENV", "development").strip().lower()
    SECRET_KEY = os.getenv("SECRET_KEY", "").strip()
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "").strip()
    CRON_SECRET = os.getenv("CRON_SECRET", "").strip()
    JWT_ACCESS_TOKEN_EXPIRES_HOURS = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRES_HOURS")
        or os.getenv("JWT_ACCESS_HOURS")
        or "24"
    )
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=JWT_ACCESS_TOKEN_EXPIRES_HOURS)

    DATABASE_URL = normalize_database_url(
        os.getenv("DATABASE_URL")
        or os.getenv("POSTGRES_URL")
        or os.getenv("SQLALCHEMY_DATABASE_URI", "")
    )
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = (
        {
            "pool_pre_ping": True,
            "pool_recycle": 300,
            "pool_size": 2,
            "max_overflow": 3,
        }
        if IS_VERCEL
        else {
            "pool_pre_ping": True,
            "pool_recycle": 300,
            "pool_size": 5,
            "max_overflow": 10,
        }
    )

    REDIS_BROKER_URL = _resolve_redis_url(
        ("REDIS_BROKER_URL", "CELERY_BROKER_URL", "REDIS_URL", "KV_URL"),
        "" if IS_VERCEL else "redis://localhost:6379/0",
    )
    REDIS_RESULT_BACKEND = _resolve_redis_url(
        ("REDIS_RESULT_BACKEND", "CELERY_RESULT_BACKEND", "REDIS_URL", "KV_URL"),
        "" if IS_VERCEL else "redis://localhost:6379/0",
    )
    REDIS_CACHE_URL = _resolve_redis_url(
        ("REDIS_CACHE_URL", "CACHE_REDIS_URL", "REDIS_URL", "KV_URL"),
        "" if IS_VERCEL else "redis://localhost:6379/1",
    )

    # Aliases preserved for existing Celery / Flask-Caching integrations
    CELERY_BROKER_URL = REDIS_BROKER_URL
    CELERY_RESULT_BACKEND = REDIS_RESULT_BACKEND
    CACHE_TYPE = (
        "NullCache"
        if IS_VERCEL and not REDIS_CACHE_URL
        else os.getenv("CACHE_TYPE", "RedisCache")
    )
    CACHE_REDIS_URL = REDIS_CACHE_URL
    CACHE_DEFAULT_TIMEOUT = int(os.getenv("CACHE_DEFAULT_TIMEOUT") or "120")
    CACHE_KEY_PREFIX = os.getenv("CACHE_KEY_PREFIX", "mad2_trek:")

    CELERY_TIMEZONE = os.getenv("CELERY_TIMEZONE", "Asia/Kolkata")
    REMINDER_CRON_HOUR = os.getenv("REMINDER_CRON_HOUR", "8")
    REMINDER_CRON_MINUTE = os.getenv("REMINDER_CRON_MINUTE", "0")
    REPORT_CRON_DAY = os.getenv("REPORT_CRON_DAY", "1")
    REPORT_CRON_HOUR = os.getenv("REPORT_CRON_HOUR", "9")
    REPORT_CRON_MINUTE = os.getenv("REPORT_CRON_MINUTE", "0")
    CELERY_DEMO_INTERVAL_SECONDS = int(
        os.getenv("CELERY_DEMO_INTERVAL_SECONDS") or "0"
    )

    SMTP_HOST = os.getenv("SMTP_HOST", "localhost").strip()
    SMTP_PORT = int(os.getenv("SMTP_PORT") or "1025")
    SMTP_USERNAME = (os.getenv("SMTP_USERNAME") or os.getenv("SMTP_USER", "")).strip()
    SMTP_USER = SMTP_USERNAME
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "false").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    SMTP_FROM_EMAIL = (
        os.getenv("SMTP_FROM_EMAIL")
        or os.getenv("MAIL_DEFAULT_SENDER")
        or "noreply@trekking.local"
    ).strip()
    MAIL_DEFAULT_SENDER = SMTP_FROM_EMAIL
    GCHAT_WEBHOOK_URL = os.getenv("GCHAT_WEBHOOK_URL", "").strip()

    CORS_ORIGINS = parse_cors_origins(
        os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    )
    EXPORTS_DIR = resolve_exports_dir(os.getenv("EXPORTS_DIR", "exports"))

    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin").strip()
    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@trekking.local").strip().lower()
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
    ADMIN_NAME = (
        os.getenv("ADMIN_NAME") or os.getenv("ADMIN_FULL_NAME") or "System Admin"
    ).strip()
    ADMIN_FULL_NAME = ADMIN_NAME
