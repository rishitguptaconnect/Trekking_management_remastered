import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR.parent / ".env")
load_dotenv(BASE_DIR / ".env")

DEFAULT_DB_PATH = (BASE_DIR / "trekking.sqlite3").as_posix()


class Config:
    SECRET_KEY = os.getenv(
        "SECRET_KEY", "mad2-trekking-dev-flask-secret-key-2026"
    )
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "SQLALCHEMY_DATABASE_URI", f"sqlite:///{DEFAULT_DB_PATH}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JWT_SECRET_KEY = os.getenv(
        "JWT_SECRET_KEY", "mad2-trekking-dev-jwt-secret-key-2026-hs256"
    )
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        hours=int(os.getenv("JWT_ACCESS_HOURS", "24"))
    )

    CACHE_TYPE = os.getenv("CACHE_TYPE", "RedisCache")
    CACHE_REDIS_URL = os.getenv("CACHE_REDIS_URL", "redis://localhost:6379/1")
    CACHE_DEFAULT_TIMEOUT = int(os.getenv("CACHE_DEFAULT_TIMEOUT", "120"))
    CACHE_KEY_PREFIX = os.getenv("CACHE_KEY_PREFIX", "mad2_trek:")

    CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
    CELERY_RESULT_BACKEND = os.getenv(
        "CELERY_RESULT_BACKEND", "redis://localhost:6379/0"
    )
    CELERY_TIMEZONE = os.getenv("CELERY_TIMEZONE", "Asia/Kolkata")
    REMINDER_CRON_HOUR = os.getenv("REMINDER_CRON_HOUR", "8")
    REMINDER_CRON_MINUTE = os.getenv("REMINDER_CRON_MINUTE", "0")
    REPORT_CRON_DAY = os.getenv("REPORT_CRON_DAY", "1")
    REPORT_CRON_HOUR = os.getenv("REPORT_CRON_HOUR", "9")
    REPORT_CRON_MINUTE = os.getenv("REPORT_CRON_MINUTE", "0")
    CELERY_DEMO_INTERVAL_SECONDS = int(
        os.getenv("CELERY_DEMO_INTERVAL_SECONDS", "0")
    )

    SMTP_HOST = os.getenv("SMTP_HOST", "localhost")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "1025"))
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "false").lower() in ("1", "true", "yes")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", "noreply@trekking.local")
    GCHAT_WEBHOOK_URL = os.getenv("GCHAT_WEBHOOK_URL", "")

    EXPORTS_DIR = os.getenv("EXPORTS_DIR", str(BASE_DIR / "exports"))

    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@trekking.com")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
    ADMIN_FULL_NAME = os.getenv("ADMIN_FULL_NAME", "System Admin")
