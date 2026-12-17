import sys
from pathlib import Path

BACKEND_DIR = str(Path(__file__).resolve().parent)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from celery import Celery, Task
from celery.schedules import crontab
from flask import Flask

_celery_instance = None


def celery_init_app(app: Flask) -> Celery:
    # Wrap every Celery task inside Flask's app_context so SQLAlchemy and current_app work in workers.
    class FlaskTask(Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery_app = Celery(
        app.import_name,
        task_cls=FlaskTask,
        broker=app.config["CELERY_BROKER_URL"],
        backend=app.config["CELERY_RESULT_BACKEND"],
        include=[
            "tasks.reminders",
            "tasks.reports",
            "tasks.exports",
        ],
    )

    demo_interval = int(app.config.get("CELERY_DEMO_INTERVAL_SECONDS", 0))
    reminder_schedule = (
        float(demo_interval)
        if demo_interval > 0
        else crontab(
            hour=str(app.config.get("REMINDER_CRON_HOUR", "8")),
            minute=str(app.config.get("REMINDER_CRON_MINUTE", "0")),
        )
    )

    report_schedule = crontab(
        day_of_month=str(app.config.get("REPORT_CRON_DAY", "1")),
        hour=str(app.config.get("REPORT_CRON_HOUR", "9")),
        minute=str(app.config.get("REPORT_CRON_MINUTE", "0")),
    )

    celery_app.conf.update(
        timezone=app.config.get("CELERY_TIMEZONE", "Asia/Kolkata"),
        enable_utc=True,
        task_track_started=True,
        beat_schedule={
            "daily-trek-reminders": {
                "task": "tasks.reminders.send_daily_trek_reminders",
                "schedule": reminder_schedule,
            },
            "monthly-admin-report": {
                "task": "tasks.reports.send_monthly_activity_report",
                "schedule": report_schedule,
            },
        },
    )

    celery_app.set_default()
    app.extensions["celery"] = celery_app
    return celery_app


# Lazy CLI entrypoint (celery -A celery_app.celery) so importing celery_init_app does not call create_app().
def __getattr__(name: str):
    global _celery_instance
    if name == "celery":
        if _celery_instance is None:
            if BACKEND_DIR not in sys.path:
                sys.path.insert(0, BACKEND_DIR)
            from app import create_app

            flask_app = create_app()
            _celery_instance = flask_app.extensions["celery"]
        return _celery_instance
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
