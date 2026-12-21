import json
import os
import uuid
from datetime import date
from pathlib import Path

from celery.result import AsyncResult
from flask import Blueprint, Response, current_app, g, jsonify, request, send_from_directory
from sqlalchemy.exc import IntegrityError

from decorators import user_required
from extensions import db
from models import (
    BOOKING_STATUS_BOOKED,
    BOOKING_STATUS_CANCELLED,
    BOOKING_STATUS_COMPLETED,
    BOOKING_STATUSES,
    DIFFICULTIES,
    PAYMENT_STATUS_PAID,
    PAYMENT_STATUS_REFUNDED,
    TREK_STATUS_APPROVED,
    TREK_STATUS_COMPLETED,
    TREK_STATUS_ONGOING,
    TREK_STATUS_OPEN,
    Booking,
    Trek,
    User,
)
from models.models import utcnow
from tasks.exports import build_user_bookings_csv, export_user_bookings_csv
from utils.cache_utils import (
    CACHE_TTL_SECONDS,
    get_cached_user_treks_catalog,
    get_redis_client,
    invalidate_trek_caches,
)
from utils.responses import json_error

user_bp = Blueprint("user", __name__, url_prefix="/api/user")


@user_bp.get("/dashboard")
@user_required
def dashboard():
    today = date.today()
    upcoming_treks = (
        Trek.query.filter(
            Trek.status.in_((TREK_STATUS_APPROVED, TREK_STATUS_OPEN)),
            Trek.start_date >= today,
        )
        .order_by(Trek.start_date.asc(), Trek.id.asc())
        .limit(6)
        .all()
    )

    active_bookings = (
        Booking.query.filter_by(
            user_id=g.current_user.id, status=BOOKING_STATUS_BOOKED
        )
        .order_by(Booking.booking_date.desc(), Booking.id.desc())
        .all()
    )
    completed_count = Booking.query.filter_by(
        user_id=g.current_user.id, status=BOOKING_STATUS_COMPLETED
    ).count()
    cancelled_count = Booking.query.filter_by(
        user_id=g.current_user.id, status=BOOKING_STATUS_CANCELLED
    ).count()

    return (
        jsonify(
            {
                "upcoming_treks": [
                    t.to_dict(include_staff=True) for t in upcoming_treks
                ],
                "active_bookings": [b.to_dict() for b in active_bookings],
                "booked_trek_ids": [b.trek_id for b in active_bookings],
                "completed_count": completed_count,
                "cancelled_count": cancelled_count,
            }
        ),
        200,
    )


@user_bp.get("/treks")
@user_required
def list_treks():
    q = (request.args.get("q") or "").strip()

    difficulty = (request.args.get("difficulty") or "").strip()
    if difficulty and difficulty not in DIFFICULTIES:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": f"Difficulty must be one of: {', '.join(DIFFICULTIES)}.",
                }
            ),
            400,
        )

    location = (request.args.get("location") or "").strip()

    max_duration = None
    raw_max_duration = (request.args.get("max_duration") or "").strip()
    if raw_max_duration:
        try:
            max_duration = int(raw_max_duration)
            if max_duration <= 0:
                raise ValueError
        except ValueError:
            return (
                jsonify(
                    {
                        "error": "Bad Request",
                        "message": "max_duration must be a positive integer.",
                    }
                ),
                400,
            )

    exact_duration = None
    raw_duration = (request.args.get("duration") or "").strip()
    if raw_duration:
        try:
            exact_duration = int(raw_duration)
            if exact_duration <= 0:
                raise ValueError
        except ValueError:
            return (
                jsonify(
                    {
                        "error": "Bad Request",
                        "message": "duration must be a positive integer.",
                    }
                ),
                400,
            )

    catalog = get_cached_user_treks_catalog(
        q=q,
        difficulty=difficulty,
        location=location,
        max_duration=max_duration,
        exact_duration=exact_duration,
        timeout=CACHE_TTL_SECONDS,
    )

    # User-specific bookings are fetched outside the shared Redis cache to prevent cross-account leakage.
    booked_trek_ids = [
        row[0]
        for row in db.session.query(Booking.trek_id)
        .filter_by(user_id=g.current_user.id, status=BOOKING_STATUS_BOOKED)
        .all()
    ]

    return (
        jsonify(
            {
                "treks": catalog["treks"],
                "booked_trek_ids": booked_trek_ids,
                "locations": catalog["locations"],
            }
        ),
        200,
    )


@user_bp.post("/treks/<int:trek_id>/book")
@user_required
def book_trek(trek_id: int):
    trek = db.session.execute(
        db.select(Trek).where(Trek.id == trek_id).with_for_update()
    ).scalar_one_or_none()
    if trek is None:
        return jsonify({"error": "Not Found", "message": "Trek not found."}), 404

    if trek.status != TREK_STATUS_OPEN:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "This trek is not open for booking.",
                }
            ),
            400,
        )

    if (trek.available_slots or 0) <= 0:
        return (
            jsonify(
                {
                    "error": "Conflict",
                    "message": "No available slots remaining for this trek.",
                }
            ),
            409,
        )

    if trek.start_date is None or trek.start_date < date.today():
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "Cannot book a trek whose start date has already passed.",
                }
            ),
            400,
        )

    if trek.assigned_staff_id is None:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "Cannot book a trek without an assigned staff member.",
                }
            ),
            400,
        )

    existing_booking = db.session.execute(
        db.select(Booking).where(
            Booking.user_id == g.current_user.id,
            Booking.trek_id == trek.id,
            Booking.status != BOOKING_STATUS_CANCELLED,
        )
    ).scalar_one_or_none()
    if existing_booking is not None:
        return json_error(
            "You already have an active booking for this trek.", status=409
        )

    # Decrement capacity and create the booking in a single transaction to keep slot counts consistent.
    booking = Booking(
        user_id=g.current_user.id,
        trek_id=trek.id,
        status=BOOKING_STATUS_BOOKED,
        payment_status=PAYMENT_STATUS_PAID,
    )
    trek.available_slots -= 1
    db.session.add(booking)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return json_error(
            "Booking conflict: no slots remaining or duplicate active booking.",
            status=409,
        )
    invalidate_trek_caches()

    return (
        jsonify(
            {
                "message": "Trek booked successfully.",
                "booking": _serialize_user_booking(booking),
            }
        ),
        201,
    )


def _serialize_user_booking(booking: Booking) -> dict:
    data = booking.to_dict(include_user=False, include_trek=True)
    trek = booking.trek
    data.update(
        {
            "trek_name": trek.name if trek else None,
            "location": trek.location if trek else None,
            "difficulty": trek.difficulty if trek else None,
            "start_date": (
                trek.start_date.isoformat() if trek and trek.start_date else None
            ),
            "end_date": (
                trek.end_date.isoformat() if trek and trek.end_date else None
            ),
            "trek_status": trek.status if trek else None,
        }
    )
    return data


@user_bp.get("/bookings")
@user_required
def list_user_bookings():
    status = (request.args.get("status") or "").strip()
    if status and status not in BOOKING_STATUSES:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": f"Status must be one of: {', '.join(BOOKING_STATUSES)}.",
                }
            ),
            400,
        )

    query = Booking.query.filter_by(user_id=g.current_user.id)
    if status:
        query = query.filter_by(status=status)

    bookings = query.order_by(Booking.booking_date.desc(), Booking.id.desc()).all()
    return jsonify({"bookings": [_serialize_user_booking(b) for b in bookings]}), 200


@user_bp.patch("/bookings/<int:booking_id>/cancel")
@user_required
def cancel_user_booking(booking_id: int):
    # Query strictly scoped to current user so other users' booking IDs return 404.
    booking_trek_id = db.session.execute(
        db.select(Booking.trek_id).where(
            Booking.id == booking_id, Booking.user_id == g.current_user.id
        )
    ).scalar_one_or_none()
    if booking_trek_id is None:
        return jsonify({"error": "Not Found", "message": "Booking not found."}), 404

    trek = db.session.execute(
        db.select(Trek).where(Trek.id == booking_trek_id).with_for_update()
    ).scalar_one_or_none()
    booking = db.session.execute(
        db.select(Booking)
        .where(Booking.id == booking_id, Booking.user_id == g.current_user.id)
        .with_for_update()
    ).scalar_one_or_none()
    if booking is None:
        db.session.rollback()
        return jsonify({"error": "Not Found", "message": "Booking not found."}), 404

    if booking.status != BOOKING_STATUS_BOOKED:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": f"Cannot cancel booking with status '{booking.status}'.",
                }
            ),
            400,
        )

    if (
        trek is None
        or trek.status in (TREK_STATUS_ONGOING, TREK_STATUS_COMPLETED)
        or (trek.start_date is not None and trek.start_date < date.today())
    ):
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "Cannot cancel a booking for a trek that has already started.",
                }
            ),
            400,
        )

    booking.status = BOOKING_STATUS_CANCELLED
    booking.cancelled_at = utcnow()
    if booking.payment_status == PAYMENT_STATUS_PAID:
        booking.payment_status = PAYMENT_STATUS_REFUNDED
    # Cap restored slots at total_slots in case capacity was reduced after booking.
    trek.available_slots = min(trek.total_slots, (trek.available_slots or 0) + 1)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return json_error(
            "Could not cancel booking due to a concurrent update conflict.",
            status=409,
        )
    invalidate_trek_caches()
    return (
        jsonify(
            {
                "message": "Booking cancelled successfully.",
                "booking": _serialize_user_booking(booking),
            }
        ),
        200,
    )


EXPORT_REDIS_PREFIX = "trekking:export:"
EXPORT_REDIS_TTL_SECONDS = 1800


def _is_vercel_runtime() -> bool:
    return os.getenv("VERCEL") == "1"


@user_bp.post("/bookings/export")
@user_required
def trigger_bookings_export():
    if _is_vercel_runtime():
        filename, csv_content = build_user_bookings_csv(g.current_user.id)
        export_id = f"u{g.current_user.id}_{uuid.uuid4().hex}"
        redis_client = get_redis_client()
        if redis_client is not None:
            try:
                redis_client.set(
                    f"{EXPORT_REDIS_PREFIX}{export_id}",
                    json.dumps(
                        {
                            "user_id": g.current_user.id,
                            "filename": filename,
                            "csv": csv_content,
                        }
                    ),
                    ex=EXPORT_REDIS_TTL_SECONDS,
                )
            except Exception as exc:
                current_app.logger.warning("Export Redis store skipped: %s", exc)
        return (
            jsonify(
                {
                    "task_id": export_id,
                    "state": "SUCCESS",
                    "filename": filename,
                    "download_url": f"/api/user/bookings/export/{export_id}/download",
                    "message": "CSV export ready.",
                }
            ),
            202,
        )

    task = export_user_bookings_csv.delay(g.current_user.id)
    return (
        jsonify(
            {
                "task_id": task.id,
                "message": "CSV export started.",
            }
        ),
        202,
    )


@user_bp.get("/bookings/export/<string:task_id>")
@user_required
def bookings_export_status(task_id: str):
    if _is_vercel_runtime():
        expected_prefix = f"u{g.current_user.id}_"
        if not task_id.startswith(expected_prefix):
            return (
                jsonify(
                    {
                        "error": "Forbidden",
                        "message": "You do not have access to this export task.",
                    }
                ),
                403,
            )

        filename = f"bookings_user_{g.current_user.id}.csv"
        redis_client = get_redis_client()
        if redis_client is not None:
            try:
                raw = redis_client.get(f"{EXPORT_REDIS_PREFIX}{task_id}")
                if raw:
                    cached = json.loads(raw)
                    if cached.get("user_id") != g.current_user.id:
                        return (
                            jsonify(
                                {
                                    "error": "Forbidden",
                                    "message": "You do not have access to this export task.",
                                }
                            ),
                            403,
                        )
                    filename = cached.get("filename") or filename
            except Exception as exc:
                current_app.logger.warning("Export Redis lookup skipped: %s", exc)

        return (
            jsonify(
                {
                    "task_id": task_id,
                    "state": "SUCCESS",
                    "filename": filename,
                    "download_url": f"/api/user/bookings/export/{task_id}/download",
                }
            ),
            200,
        )

    celery_app = current_app.extensions["celery"]
    result = AsyncResult(task_id, app=celery_app)

    if result.state == "SUCCESS":
        filename = result.result
        expected_prefix = f"bookings_user_{g.current_user.id}_"
        if not isinstance(filename, str) or not filename.startswith(expected_prefix):
            return (
                jsonify(
                    {
                        "error": "Forbidden",
                        "message": "You do not have access to this export task.",
                    }
                ),
                403,
            )
        return (
            jsonify(
                {
                    "task_id": task_id,
                    "state": "SUCCESS",
                    "filename": filename,
                    "download_url": f"/api/user/bookings/export/{task_id}/download",
                }
            ),
            200,
        )

    if result.state == "FAILURE":
        return (
            jsonify(
                {
                    "task_id": task_id,
                    "state": "FAILURE",
                    "message": str(result.result),
                }
            ),
            200,
        )

    return jsonify({"task_id": task_id, "state": result.state}), 200


@user_bp.get("/bookings/export/<string:task_id>/download")
@user_required
def download_bookings_export(task_id: str):
    if _is_vercel_runtime():
        expected_prefix = f"u{g.current_user.id}_"
        if not task_id.startswith(expected_prefix):
            return (
                jsonify(
                    {
                        "error": "Forbidden",
                        "message": "You do not have permission to download this file.",
                    }
                ),
                403,
            )

        filename = None
        csv_content = None
        redis_client = get_redis_client()
        if redis_client is not None:
            try:
                raw = redis_client.get(f"{EXPORT_REDIS_PREFIX}{task_id}")
                if raw:
                    cached = json.loads(raw)
                    if cached.get("user_id") != g.current_user.id:
                        return (
                            jsonify(
                                {
                                    "error": "Forbidden",
                                    "message": "You do not have permission to download this file.",
                                }
                            ),
                            403,
                        )
                    filename = cached.get("filename")
                    csv_content = cached.get("csv")
            except Exception as exc:
                current_app.logger.warning("Export Redis download read skipped: %s", exc)

        if not filename or csv_content is None:
            filename, csv_content = build_user_bookings_csv(g.current_user.id)

        return Response(
            csv_content,
            status=200,
            mimetype="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    celery_app = current_app.extensions["celery"]
    result = AsyncResult(task_id, app=celery_app)

    if result.state != "SUCCESS":
        return (
            jsonify(
                {
                    "error": "Not Found",
                    "message": "Export file is not ready for download.",
                }
            ),
            404,
        )

    filename = result.result
    expected_prefix = f"bookings_user_{g.current_user.id}_"
    if (
        not isinstance(filename, str)
        or "/" in filename
        or "\\" in filename
        or not filename.startswith(expected_prefix)
    ):
        return (
            jsonify(
                {
                    "error": "Forbidden",
                    "message": "You do not have permission to download this file.",
                }
            ),
            403,
        )

    exports_dir = Path(current_app.config["EXPORTS_DIR"]).resolve()
    file_path = exports_dir / filename
    if not file_path.is_file():
        return (
            jsonify({"error": "Not Found", "message": "Export file no longer exists."}),
            404,
        )

    return send_from_directory(
        str(exports_dir),
        filename,
        as_attachment=True,
        download_name=filename,
        mimetype="text/csv",
    )


@user_bp.get("/profile")
@user_required
def get_profile():
    return jsonify(g.current_user.to_dict()), 200


@user_bp.put("/profile")
@user_required
def update_profile():
    user = g.current_user
    data = request.get_json(silent=True) or {}

    full_name = (
        data.get("full_name") if "full_name" in data else (user.full_name or "")
    )
    full_name = (full_name or "").strip()

    email = data.get("email") if "email" in data else (user.email or "")
    email = (email or "").strip().lower()

    raw_contact = data.get("contact") if "contact" in data else user.contact
    contact = (raw_contact or "").strip() or None if isinstance(raw_contact, str) else None

    if not full_name:
        return (
            jsonify({"error": "Bad Request", "message": "Full name is required."}),
            400,
        )

    if not email or "@" not in email or "." not in email.split("@")[-1]:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "Please provide a valid email address.",
                }
            ),
            400,
        )

    email_clash = User.query.filter(
        db.func.lower(User.email) == email.lower(),
        User.id != user.id,
    ).first()
    if email_clash is not None:
        return json_error(
            "Email is already in use by another account.",
            status=400,
            field_errors={"email": "Email is already in use by another account."},
        )

    new_password = data.get("new_password") or ""
    confirm_password = data.get("confirm_password") or ""
    if new_password or confirm_password:
        if len(new_password) < 6:
            return (
                jsonify(
                    {
                        "error": "Bad Request",
                        "message": "New password must be at least 6 characters long.",
                    }
                ),
                400,
            )
        if new_password != confirm_password:
            return (
                jsonify(
                    {
                        "error": "Bad Request",
                        "message": "New password and confirm password do not match.",
                    }
                ),
                400,
            )
        user.set_password(new_password)

    user.full_name = full_name
    user.email = email
    user.contact = contact
    db.session.commit()
    invalidate_trek_caches()

    return (
        jsonify(
            {
                "message": "Profile updated successfully.",
                "user": user.to_dict(),
            }
        ),
        200,
    )
