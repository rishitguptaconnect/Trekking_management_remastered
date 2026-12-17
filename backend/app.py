import sys
from pathlib import Path

BACKEND_DIR = str(Path(__file__).resolve().parent)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import click
from flask import Flask, jsonify

from celery_app import celery_init_app
from config import Config
from extensions import cache, cors, db, jwt
from models import ROLE_ADMIN, User
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.public import public_bp
from routes.staff import staff_bp
from routes.user import user_bp


def seed_admin(app: Flask) -> None:
    with app.app_context():
        # Single-admin invariant: never create a second admin account.
        if User.query.filter_by(role=ROLE_ADMIN).first() is not None:
            return

        admin = User(
            username=app.config["ADMIN_USERNAME"],
            email=app.config["ADMIN_EMAIL"],
            full_name=app.config["ADMIN_FULL_NAME"],
            role=ROLE_ADMIN,
            is_blacklisted=False,
        )
        admin.set_password(app.config["ADMIN_PASSWORD"])
        db.session.add(admin)
        db.session.commit()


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


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={
            r"/api/*": {
                "origins": ["http://localhost:5173", "http://127.0.0.1:5173"],
                "allow_headers": ["Authorization", "Content-Type"],
                "expose_headers": ["Content-Disposition"],
                "methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            }
        },
    )
    cache.init_app(
        app,
        config={
            "CACHE_TYPE": app.config.get("CACHE_TYPE", "RedisCache"),
            "CACHE_REDIS_URL": app.config["CACHE_REDIS_URL"],
            "CACHE_DEFAULT_TIMEOUT": app.config.get("CACHE_DEFAULT_TIMEOUT", 120),
            "CACHE_KEY_PREFIX": app.config.get("CACHE_KEY_PREFIX", "mad2_trek:"),
        },
    )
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

    @app.get("/api/health")
    def health_check():
        return jsonify({"status": "ok"}), 200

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

    with app.app_context():
        db.create_all()
        seed_admin(app)

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(debug=True, port=5000)
