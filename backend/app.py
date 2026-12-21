import hmac
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

BACKEND_DIR = str(Path(__file__).resolve().parent)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import click
from flask import Flask, jsonify, redirect, request

from celery_app import celery_init_app
from config import Config, validate_production_config
from extensions import cache, cors, db, jwt, migrate
from models import ROLE_ADMIN, User
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.public import public_bp
from routes.staff import staff_bp
from routes.user import user_bp


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(400)
    def bad_request(error):
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": getattr(error, "description", str(error)),
                }
            ),
            400,
        )

    @app.errorhandler(403)
    def forbidden(error):
        return (
            jsonify(
                {
                    "error": "Forbidden",
                    "message": getattr(error, "description", str(error)),
                }
            ),
            403,
        )

    @app.errorhandler(404)
    def not_found(error):
        return (
            jsonify(
                {
                    "error": "Not Found",
                    "message": getattr(error, "description", str(error)),
                }
            ),
            404,
        )

    @app.errorhandler(409)
    def conflict(error):
        return (
            jsonify(
                {
                    "error": "Conflict",
                    "message": getattr(error, "description", str(error)),
                }
            ),
            409,
        )

    @app.errorhandler(500)
    def internal_server_error(error):
        db.session.rollback()
        return (
            jsonify(
                {
                    "error": "Internal Server Error",
                    "message": "An unexpected internal error occurred.",
                }
            ),
            500,
        )


def register_jwt_handlers() -> None:
    @jwt.unauthorized_loader
    def missing_token_callback(reason):
        return jsonify({"error": "Unauthorized", "message": reason}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        return jsonify({"error": "Unauthorized", "message": reason}), 401

    @jwt.expired_token_loader
    def expired_token_callback(_jwt_header, _jwt_payload):
        return (
            jsonify({"error": "Unauthorized", "message": "Token has expired."}),
            401,
        )


def _build_cache_config(app_config) -> dict:
    cache_type = (app_config.get("CACHE_TYPE") or "RedisCache").strip()
    redis_cache_url = (app_config.get("REDIS_CACHE_URL") or "").strip()
    if cache_type != "RedisCache" or not redis_cache_url:
        return {"CACHE_TYPE": "NullCache"}

    parsed = urlparse(redis_cache_url)
    db_index = 0
    path_segment = (parsed.path or "").strip("/")
    if path_segment.isdigit():
        db_index = int(path_segment)

    return {
        "CACHE_TYPE": "RedisCache",
        "CACHE_REDIS_URL": redis_cache_url,
        "CACHE_REDIS_DB": db_index,
        "CACHE_DEFAULT_TIMEOUT": app_config.get("CACHE_DEFAULT_TIMEOUT", 120),
        "CACHE_KEY_PREFIX": app_config.get("CACHE_KEY_PREFIX", "mad2_trek:"),
        "CACHE_OPTIONS": {
            "socket_connect_timeout": 2,
            "socket_timeout": 2,
        },
    }


def _verify_cron_bearer(app: Flask) -> bool:
    expected = (app.config.get("CRON_SECRET") or "").strip()
    if not expected:
        return False
    auth_header = request.headers.get("Authorization") or ""
    if not auth_header.startswith("Bearer "):
        return False
    token = auth_header[len("Bearer "):].strip()
    return bool(token) and hmac.compare_digest(token, expected)


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)
    validate_production_config(app.config)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={
            r"/api/*": {
                "origins": app.config["CORS_ORIGINS"],
                "allow_headers": ["Authorization", "Content-Type"],
                "expose_headers": ["Content-Disposition"],
                "methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            }
        },
    )
    cache.init_app(app, config=_build_cache_config(app.config))
    if os.getenv("VERCEL") != "1":
        celery_init_app(app)

    register_error_handlers(app)
    register_jwt_handlers()

    @app.after_request
    def normalize_error_json(response):
        if response.status_code >= 400 and response.is_json:
            data = response.get_json(silent=True)
            if isinstance(data, dict):
                msg = data.get("message") or data.get("error") or "Request failed."
                data.setdefault("error", "Error")
                data.setdefault("message", msg)
                data.setdefault("errors", [msg])
                response.set_data(jsonify(data).get_data())
        return response

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(staff_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(public_bp)

    @app.get("/")
    def root_index():
        origins = app.config.get("CORS_ORIGINS") or []
        frontend_url = next(
            (origin for origin in origins if origin.startswith("https://")),
            None,
        )
        if (
            os.getenv("VERCEL") == "1"
            and frontend_url
            and request.accept_mimetypes.accept_html
            and request.accept_mimetypes.best != "application/json"
        ):
            return redirect(frontend_url, code=302)
        return (
            jsonify(
                {
                    "service": "SummitOps Trekking Management API",
                    "status": "ok",
                    "health": "/api/health",
                    "frontend": frontend_url,
                }
            ),
            200,
        )

    @app.get("/favicon.ico")
    def favicon():
        return "", 204

    @app.get("/api/health")
    def health_check():
        return jsonify({"status": "ok"}), 200

    @app.get("/api/cron/daily-reminders")
    def cron_daily_reminders():
        if not _verify_cron_bearer(app):
            return jsonify({"error": "Unauthorized", "message": "Invalid cron credentials."}), 401
        from tasks.reminders import send_daily_trek_reminders

        res = send_daily_trek_reminders()
        return jsonify({"status": "ok", "result": res}), 200

    @app.get("/api/cron/monthly-report")
    def cron_monthly_report():
        if not _verify_cron_bearer(app):
            return jsonify({"error": "Unauthorized", "message": "Invalid cron credentials."}), 401
        from tasks.reports import send_monthly_activity_report

        res = send_monthly_activity_report()
        return jsonify({"status": "ok", "result": res}), 200

    def _seed_admin_if_missing() -> tuple[str, str, str]:
        username = (app.config.get("ADMIN_USERNAME") or "admin").strip()
        email = (app.config.get("ADMIN_EMAIL") or "admin@trekking.local").strip().lower()
        password = app.config.get("ADMIN_PASSWORD") or ""
        full_name = (app.config.get("ADMIN_NAME") or "System Admin").strip()

        if not password:
            raise ValueError(
                "ADMIN_PASSWORD is required in backend/.env or environment variables."
            )

        existing = User.query.filter(
            db.or_(
                db.func.lower(User.username) == username.lower(),
                db.func.lower(User.email) == email.lower(),
                User.role == ROLE_ADMIN,
            )
        ).first()
        if existing is not None:
            return "skipped", existing.username, existing.email

        admin = User(
            username=username,
            email=email,
            full_name=full_name,
            role=ROLE_ADMIN,
            is_blacklisted=False,
        )
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        return "created", admin.username, admin.email

    @app.post("/api/cron/bootstrap")
    def cron_bootstrap():
        if not _verify_cron_bearer(app):
            return jsonify({"error": "Unauthorized", "message": "Invalid cron credentials."}), 401
        from flask_migrate import upgrade

        migrations_dir = str(Path(__file__).resolve().parent / "migrations")
        upgrade(directory=migrations_dir)
        revision = db.session.execute(
            db.text("SELECT version_num FROM alembic_version LIMIT 1")
        ).scalar()
        admin_status, admin_username, _admin_email = _seed_admin_if_missing()
        return (
            jsonify(
                {
                    "status": "ok",
                    "revision": revision,
                    "admin_status": admin_status,
                    "admin_username": admin_username,
                }
            ),
            200,
        )

    @app.cli.command("run-reminders")
    def cli_run_reminders():
        from tasks.reminders import send_daily_trek_reminders

        res = send_daily_trek_reminders()
        click.echo(f"Daily reminders executed: {res}")

    @app.cli.command("run-monthly-report")
    @click.option("--current-month", is_flag=True, help="Generate report for the current month instead of previous month.")
    def cli_run_monthly_report(current_month: bool):
        from datetime import date
        from tasks.reports import send_monthly_activity_report

        today = date.today()
        res = (
            send_monthly_activity_report(year=today.year, month=today.month)
            if current_month
            else send_monthly_activity_report()
        )
        click.echo(f"Monthly report executed: {res}")

    @app.cli.command("seed-admin")
    def cli_seed_admin():
        try:
            status, username, email = _seed_admin_if_missing()
        except ValueError as err:
            raise click.ClickException(str(err)) from err

        if status == "skipped":
            click.echo("Admin already exists — skipping")
            return
        click.echo(f"Seeded admin user '{username}' ({email}).")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
