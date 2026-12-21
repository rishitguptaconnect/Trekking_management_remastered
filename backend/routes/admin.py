import os
from datetime import date, datetime

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from decorators import admin_required
from extensions import cache, db
from models import (
    BOOKING_STATUS_BOOKED,
    BOOKING_STATUS_CANCELLED,
    DIFFICULTIES,
    PAYMENT_STATUS_PAID,
    PAYMENT_STATUS_REFUNDED,
    ROLE_STAFF,
    ROLE_USER,
    TREK_STATUS_APPROVED,
    TREK_STATUS_COMPLETED,
    TREK_STATUS_PENDING,
    TREK_STATUSES,
    Booking,
    Trek,
    User,
)
from models.models import utcnow
from tasks.reminders import send_daily_trek_reminders
from tasks.reports import send_monthly_activity_report
from utils.cache_utils import CACHE_TTL_SECONDS, invalidate_trek_caches
from utils.responses import json_error

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


def parse_date(value, field_name: str):
    raw = (value or "").strip() if isinstance(value, str) else ""
    if not raw:
        raise ValueError(f"{field_name} is required.")
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a valid YYYY-MM-DD date.") from exc


def parse_positive_int(value, field_name: str) -> int:
    if isinstance(value, bool) or value is None or value == "":
        raise ValueError(f"{field_name} must be a positive integer.")
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a positive integer.") from exc
    if parsed <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")
    return parsed


def search_filter(query, term: str, model):
    cleaned = (term or "").strip()
    if not cleaned:
        return query
    if cleaned.isdigit():
        return query.filter(model.id == int(cleaned))

    pattern = f"%{cleaned}%"
    if model is User:
        return query.filter(
            db.or_(
                User.full_name.ilike(pattern),
                User.username.ilike(pattern),
            )
        )
    if model is Trek:
        return query.filter(Trek.name.ilike(pattern))
    return query


def _validate_trek_payload(data: dict) -> dict:
    name = (data.get("name") or "").strip()
    location = (data.get("location") or "").strip()
    difficulty = (data.get("difficulty") or "").strip()
    description = (data.get("description") or "").strip()
    instructions = (data.get("instructions") or "").strip() or None

    if not name:
        raise ValueError("Trek name is required.")
    if not location:
        raise ValueError("Location is required.")
    if difficulty not in DIFFICULTIES:
        raise ValueError(f"Difficulty must be one of: {', '.join(DIFFICULTIES)}.")
    if not description:
        raise ValueError("Description is required.")

    duration_days = parse_positive_int(data.get("duration_days"), "Duration (days)")
    total_slots = parse_positive_int(data.get("total_slots"), "Total slots")
    start_date = parse_date(data.get("start_date"), "Start date")
    end_date = parse_date(data.get("end_date"), "End date")

    if end_date < start_date:
        raise ValueError("End date must be on or after start date.")

    return {
        "name": name,
        "location": location,
        "difficulty": difficulty,
        "duration_days": duration_days,
        "total_slots": total_slots,
        "start_date": start_date,
        "end_date": end_date,
        "description": description,
        "instructions": instructions,
    }


@admin_bp.get("/dashboard")
@admin_required
@cache.cached(timeout=CACHE_TTL_SECONDS)
def dashboard():
    total_treks = Trek.query.count()
    total_users = User.query.filter_by(role=ROLE_USER).count()
    total_staff = User.query.filter_by(role=ROLE_STAFF).count()
    total_bookings = Booking.query.count()
    unassigned_treks = Trek.query.filter(Trek.assigned_staff_id.is_(None)).count()

    all_treks = Trek.query.all()
    popular_treks = sorted(
        all_treks, key=lambda t: (t.booked_count, t.id), reverse=True
    )[:5]

    recent_bookings = (
        Booking.query.order_by(Booking.booking_date.desc(), Booking.id.desc())
        .limit(5)
        .all()
    )

    treks_by_status = {status: 0 for status in TREK_STATUSES}
    for status, count in (
        db.session.query(Trek.status, db.func.count(Trek.id))
        .group_by(Trek.status)
        .all()
    ):
        treks_by_status[status] = count

    treks_by_difficulty = {diff: 0 for diff in DIFFICULTIES}
    for diff, count in (
        db.session.query(Trek.difficulty, db.func.count(Trek.id))
        .group_by(Trek.difficulty)
        .all()
    ):
        treks_by_difficulty[diff] = count

    today = date.today()
    months = []
    yr, mo = today.year, today.month
    for _ in range(6):
        months.append((yr, mo))
        mo -= 1
        if mo == 0:
            mo = 12
            yr -= 1
    months.reverse()

    earliest_yr, earliest_mo = months[0]
    earliest_dt = datetime(earliest_yr, earliest_mo, 1, 0, 0, 0)
    recent_6m_bookings = Booking.query.filter(
        Booking.booking_date >= earliest_dt
    ).all()

    participation_map = {ym: 0 for ym in months}
    cancelled_map = {ym: 0 for ym in months}
    for bk in recent_6m_bookings:
        if bk.booking_date is None:
            continue
        key = (bk.booking_date.year, bk.booking_date.month)
        if key in participation_map:
            if bk.status == BOOKING_STATUS_CANCELLED:
                cancelled_map[key] += 1
            else:
                participation_map[key] += 1

    month_labels = [date(y, m, 1).strftime("%b %Y") for y, m in months]
    monthly_bookings = {
        "labels": month_labels,
        "counts": [participation_map[ym] for ym in months],
        "cancelled_counts": [cancelled_map[ym] for ym in months],
    }

    return (
        jsonify(
            {
                "total_treks": total_treks,
                "total_users": total_users,
                "total_staff": total_staff,
                "total_bookings": total_bookings,
                "unassigned_treks": unassigned_treks,
                "popular_treks": [t.to_dict(include_staff=True) for t in popular_treks],
                "recent_bookings": [b.to_dict() for b in recent_bookings],
                "treks_by_status": treks_by_status,
                "status_distribution": treks_by_status,
                "treks_by_difficulty": treks_by_difficulty,
                "monthly_bookings": monthly_bookings,
            }
        ),
        200,
    )


@admin_bp.get("/treks")
@admin_required
@cache.cached(timeout=CACHE_TTL_SECONDS, query_string=True)
def list_treks():
    query = search_filter(Trek.query, request.args.get("q", ""), Trek)
    status = (request.args.get("status") or "").strip()
    if status:
        query = query.filter(Trek.status == status)

    treks = query.order_by(Trek.start_date.desc(), Trek.id.desc()).all()
    active_staff = (
        User.query.filter_by(role=ROLE_STAFF, is_blacklisted=False)
        .order_by(User.full_name.asc())
        .all()
    )

    return (
        jsonify(
            {
                "treks": [t.to_dict(include_staff=True) for t in treks],
                "active_staff": [s.to_dict() for s in active_staff],
            }
        ),
        200,
    )


@admin_bp.post("/treks")
@admin_required
def create_trek():
    data = request.get_json(silent=True) or {}
    try:
        validated = _validate_trek_payload(data)
    except ValueError as err:
        return jsonify({"error": "Bad Request", "message": str(err)}), 400

    trek = Trek(
        **validated,
        available_slots=validated["total_slots"],
        status=TREK_STATUS_PENDING,
        assigned_staff_id=None,
    )
    db.session.add(trek)
    db.session.commit()
    invalidate_trek_caches()
    return jsonify(trek.to_dict(include_staff=True)), 201


def _active_bookings_count(trek_id: int) -> int:
    return (
        db.session.execute(
            db.select(db.func.count(Booking.id)).where(
                Booking.trek_id == trek_id,
                Booking.status != BOOKING_STATUS_CANCELLED,
            )
        ).scalar_one()
        or 0
    )


@admin_bp.put("/treks/<int:trek_id>")
@admin_required
def update_trek(trek_id: int):
    trek = db.session.execute(
        db.select(Trek).where(Trek.id == trek_id).with_for_update()
    ).scalar_one_or_none()
    if trek is None:
        return jsonify({"error": "Not Found", "message": "Trek not found."}), 404

    data = request.get_json(silent=True) or {}
    try:
        validated = _validate_trek_payload(data)
    except ValueError as err:
        return jsonify({"error": "Bad Request", "message": str(err)}), 400

    booked_count = _active_bookings_count(trek.id)
    if validated["total_slots"] < booked_count:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": f"Total slots ({validated['total_slots']}) cannot be less than active bookings ({booked_count}).",
                }
            ),
            400,
        )

    for key, value in validated.items():
        setattr(trek, key, value)

    trek.available_slots = (
        0
        if trek.status == TREK_STATUS_COMPLETED
        else validated["total_slots"] - booked_count
    )
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return json_error(
            "Trek update conflicted with a concurrent booking change.", status=409
        )
    invalidate_trek_caches()
    return jsonify(trek.to_dict(include_staff=True)), 200


@admin_bp.delete("/treks/<int:trek_id>")
@admin_required
def delete_trek(trek_id: int):
    trek = db.session.execute(
        db.select(Trek).where(Trek.id == trek_id).with_for_update()
    ).scalar_one_or_none()
    if trek is None:
        return jsonify({"error": "Not Found", "message": "Trek not found."}), 404

    if _active_bookings_count(trek.id) > 0:
        return (
            jsonify(
                {
                    "error": "Conflict",
                    "message": "Cannot delete a trek that has active or completed bookings.",
                }
            ),
            409,
        )

    db.session.delete(trek)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return json_error(
            "Cannot delete trek due to concurrent booking activity.", status=409
        )
    invalidate_trek_caches()
    return jsonify({"message": "Trek deleted successfully."}), 200


@admin_bp.patch("/treks/<int:trek_id>/assign")
@admin_required
def assign_trek_staff(trek_id: int):
    trek = db.session.get(Trek, trek_id)
    if trek is None:
        return jsonify({"error": "Not Found", "message": "Trek not found."}), 404

    if trek.status == TREK_STATUS_COMPLETED:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "Cannot modify staff assignment for a completed trek.",
                }
            ),
            400,
        )

    data = request.get_json(silent=True) or {}
    raw_staff_id = data.get("staff_id")

    if raw_staff_id is None or raw_staff_id == "":
        trek.assigned_staff_id = None
        trek.status = TREK_STATUS_PENDING
        db.session.commit()
        invalidate_trek_caches()
        return jsonify(trek.to_dict(include_staff=True)), 200

    try:
        staff_id = parse_positive_int(raw_staff_id, "Staff ID")
    except ValueError as err:
        return jsonify({"error": "Bad Request", "message": str(err)}), 400

    staff = db.session.get(User, staff_id)
    if staff is None or staff.role != ROLE_STAFF:
        return (
            jsonify({"error": "Bad Request", "message": "Staff member not found."}),
            400,
        )
    if staff.is_blacklisted:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "Cannot assign a blacklisted staff member.",
                }
            ),
            400,
        )

    trek.assigned_staff_id = staff.id
    if trek.status == TREK_STATUS_PENDING:
        trek.status = TREK_STATUS_APPROVED

    db.session.commit()
    invalidate_trek_caches()
    return jsonify(trek.to_dict(include_staff=True)), 200


def _serialize_staff(staff: User) -> dict:
    item = staff.to_dict()
    item["assigned_treks_count"] = len(staff.assigned_treks)
    item["active_treks_count"] = sum(
        1 for t in staff.assigned_treks if t.status != TREK_STATUS_COMPLETED
    )
    return item


@admin_bp.get("/staff")
@admin_required
def list_staff():
    query = User.query.filter_by(role=ROLE_STAFF)
    query = search_filter(query, request.args.get("q", ""), User)
    staff_members = query.order_by(User.created_at.desc(), User.id.desc()).all()
    return jsonify({"staff": [_serialize_staff(s) for s in staff_members]}), 200


@admin_bp.post("/staff")
@admin_required
def create_staff():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    full_name = (data.get("full_name") or "").strip()
    contact = (data.get("contact") or "").strip() or None
    password = data.get("password") or ""

    if not username or not email or not full_name or not password:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "Username, email, full name, and password are required.",
                }
            ),
            400,
        )

    if "@" not in email or "." not in email.split("@")[-1]:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "Please provide a valid email address.",
                }
            ),
            400,
        )

    if len(password) < 6:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "Password must be at least 6 characters long.",
                }
            ),
            400,
        )

    if User.query.filter(db.func.lower(User.username) == username.lower()).first():
        return json_error(
            "Username is already taken.",
            status=400,
            field_errors={"username": "Username is already taken."},
        )

    if User.query.filter(db.func.lower(User.email) == email.lower()).first():
        return json_error(
            "Email is already registered.",
            status=400,
            field_errors={"email": "Email is already registered."},
        )

    staff = User(
        username=username,
        email=email,
        full_name=full_name,
        contact=contact,
        role=ROLE_STAFF,
        is_blacklisted=False,
    )
    staff.set_password(password)
    db.session.add(staff)
    db.session.commit()
    invalidate_trek_caches()
    return jsonify(_serialize_staff(staff)), 201


@admin_bp.patch("/staff/<int:staff_id>/blacklist")
@admin_required
def toggle_staff_blacklist(staff_id: int):
    staff = db.session.get(User, staff_id)
    if staff is None or staff.role != ROLE_STAFF:
        return (
            jsonify({"error": "Not Found", "message": "Staff member not found."}),
            404,
        )

    staff.is_blacklisted = not staff.is_blacklisted
    unassigned_count = 0

    if staff.is_blacklisted:
        # Blacklisted staff cannot lead active treks; completed historical treks stay intact.
        for trek in list(staff.assigned_treks):
            if trek.status != TREK_STATUS_COMPLETED:
                trek.assigned_staff_id = None
                trek.status = TREK_STATUS_PENDING
                unassigned_count += 1

    db.session.commit()
    invalidate_trek_caches()
    db.session.refresh(staff)
    result = _serialize_staff(staff)
    result["unassigned_treks"] = unassigned_count
    return jsonify(result), 200


def _serialize_user(user: User) -> dict:
    item = user.to_dict()
    item["bookings_count"] = len(user.bookings)
    item["active_bookings_count"] = sum(
        1 for b in user.bookings if b.status == BOOKING_STATUS_BOOKED
    )
    return item


@admin_bp.get("/users")
@admin_required
def list_users():
    query = User.query.filter_by(role=ROLE_USER)
    query = search_filter(query, request.args.get("q", ""), User)
    users = query.order_by(User.created_at.desc(), User.id.desc()).all()
    return jsonify({"users": [_serialize_user(u) for u in users]}), 200


@admin_bp.patch("/users/<int:user_id>/blacklist")
@admin_required
def toggle_user_blacklist(user_id: int):
    user = db.session.execute(
        db.select(User)
        .where(User.id == user_id, User.role == ROLE_USER)
        .with_for_update()
    ).scalar_one_or_none()
    if user is None:
        return jsonify({"error": "Not Found", "message": "Trekker not found."}), 404

    user.is_blacklisted = not user.is_blacklisted
    cancelled_count = 0

    if user.is_blacklisted:
        trek_ids = (
            db.session.execute(
                db.select(Booking.trek_id)
                .where(
                    Booking.user_id == user.id,
                    Booking.status == BOOKING_STATUS_BOOKED,
                )
                .distinct()
                .order_by(Booking.trek_id.asc())
            )
            .scalars()
            .all()
        )
        locked_treks = {}
        if trek_ids:
            treks = (
                db.session.execute(
                    db.select(Trek)
                    .where(Trek.id.in_(trek_ids))
                    .order_by(Trek.id.asc())
                    .with_for_update()
                )
                .scalars()
                .all()
            )
            locked_treks = {t.id: t for t in treks}

        booked_rows = (
            db.session.execute(
                db.select(Booking)
                .where(
                    Booking.user_id == user.id,
                    Booking.status == BOOKING_STATUS_BOOKED,
                )
                .order_by(Booking.id.asc())
                .with_for_update()
            )
            .scalars()
            .all()
        )
        now = utcnow()
        for booking in booked_rows:
            booking.status = BOOKING_STATUS_CANCELLED
            booking.cancelled_at = now
            if booking.payment_status == PAYMENT_STATUS_PAID:
                booking.payment_status = PAYMENT_STATUS_REFUNDED
            trek = locked_treks.get(booking.trek_id)
            if trek is not None:
                trek.available_slots = min(
                    trek.total_slots,
                    (trek.available_slots or 0) + 1,
                )
            cancelled_count += 1

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return json_error(
            "Blacklist update conflicted with a concurrent booking change.",
            status=409,
        )
    invalidate_trek_caches()
    result = _serialize_user(user)
    result["cancelled_bookings"] = cancelled_count
    return jsonify(result), 200


@admin_bp.get("/bookings")
@admin_required
def list_bookings():
    query = Booking.query.join(User, Booking.user_id == User.id).join(
        Trek, Booking.trek_id == Trek.id
    )
    term = (request.args.get("q") or "").strip()
    status = (request.args.get("status") or "").strip()

    if term:
        if term.isdigit():
            query = query.filter(Booking.id == int(term))
        else:
            pattern = f"%{term}%"
            query = query.filter(
                db.or_(
                    User.full_name.ilike(pattern),
                    Trek.name.ilike(pattern),
                )
            )

    if status:
        query = query.filter(Booking.status == status)

    bookings = query.order_by(Booking.booking_date.desc(), Booking.id.desc()).all()
    return jsonify({"bookings": [b.to_dict() for b in bookings]}), 200


@admin_bp.post("/jobs/daily-reminders")
@admin_required
def trigger_daily_reminders():
    if os.getenv("VERCEL") == "1":
        res = send_daily_trek_reminders()
        return (
            jsonify(
                {
                    "message": "Daily trek reminders executed.",
                    "result": res,
                }
            ),
            200,
        )

    task = send_daily_trek_reminders.delay()
    return (
        jsonify(
            {
                "task_id": task.id,
                "message": "Daily trek reminder task queued.",
            }
        ),
        202,
    )


@admin_bp.post("/jobs/monthly-report")
@admin_required
def trigger_monthly_report():
    data = request.get_json(silent=True) or {}
    year = data.get("year")
    month = data.get("month")
    if year is not None or month is not None:
        try:
            year = parse_positive_int(year, "Year")
            month = parse_positive_int(month, "Month")
            if month > 12:
                raise ValueError("Month must be between 1 and 12.")
        except ValueError as err:
            return jsonify({"error": "Bad Request", "message": str(err)}), 400

    if os.getenv("VERCEL") == "1":
        res = send_monthly_activity_report(year=year, month=month)
        return (
            jsonify(
                {
                    "message": "Monthly activity report executed.",
                    "result": res,
                }
            ),
            200,
        )

    task = send_monthly_activity_report.delay(year=year, month=month)
    return (
        jsonify(
            {
                "task_id": task.id,
                "message": "Monthly activity report task queued.",
            }
        ),
        202,
    )
