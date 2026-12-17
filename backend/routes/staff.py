from flask import Blueprint, abort, g, jsonify, request

from decorators import staff_required
from extensions import db
from models import (
    BOOKING_STATUS_BOOKED,
    BOOKING_STATUS_CANCELLED,
    BOOKING_STATUS_COMPLETED,
    PAYMENT_STATUS_PAID,
    PAYMENT_STATUS_REFUNDED,
    TREK_STATUS_APPROVED,
    TREK_STATUS_CLOSED,
    TREK_STATUS_COMPLETED,
    TREK_STATUS_ONGOING,
    TREK_STATUS_OPEN,
    Booking,
    Trek,
)
from models.models import utcnow
from utils.cache_utils import invalidate_trek_caches

staff_bp = Blueprint("staff", __name__, url_prefix="/api/staff")

# Allowed trek lifecycle transitions enforced for assigned staff.
STATUS_TRANSITIONS = {
    TREK_STATUS_APPROVED: (TREK_STATUS_OPEN,),
    TREK_STATUS_OPEN: (TREK_STATUS_CLOSED, TREK_STATUS_ONGOING),
    TREK_STATUS_CLOSED: (TREK_STATUS_OPEN, TREK_STATUS_ONGOING),
    TREK_STATUS_ONGOING: (TREK_STATUS_COMPLETED,),
    TREK_STATUS_COMPLETED: (),
}


def get_owned_trek(trek_id: int) -> Trek:
    trek = db.session.get(Trek, trek_id)
    if trek is None:
        abort(404, description="Trek not found.")
    if trek.assigned_staff_id != g.current_user.id:
        abort(403, description="You are not assigned to manage this trek.")
    return trek


def _build_trek_detail(trek: Trek) -> dict:
    bookings = (
        Booking.query.filter_by(trek_id=trek.id)
        .order_by(Booking.booking_date.desc(), Booking.id.desc())
        .all()
    )
    max_available = max(0, trek.total_slots - trek.booked_count)
    return {
        "trek": trek.to_dict(include_staff=True),
        "allowed_next_statuses": list(STATUS_TRANSITIONS.get(trek.status, ())),
        "max_available_slots": max_available,
        "participants": [
            b.to_dict(include_user=True, include_trek=False) for b in bookings
        ],
    }


@staff_bp.get("/dashboard")
@staff_required
def dashboard():
    treks = (
        Trek.query.filter_by(assigned_staff_id=g.current_user.id)
        .order_by(Trek.start_date.asc(), Trek.id.asc())
        .all()
    )
    total_participants = sum(t.booked_count for t in treks)
    open_treks = sum(1 for t in treks if t.status == TREK_STATUS_OPEN)

    return (
        jsonify(
            {
                "treks": [t.to_dict(include_staff=True) for t in treks],
                "total_assigned_treks": len(treks),
                "total_participants": total_participants,
                "open_treks": open_treks,
            }
        ),
        200,
    )


@staff_bp.get("/treks/<int:trek_id>")
@staff_required
def trek_detail(trek_id: int):
    trek = get_owned_trek(trek_id)
    return jsonify(_build_trek_detail(trek)), 200


@staff_bp.patch("/treks/<int:trek_id>/slots")
@staff_required
def update_slots(trek_id: int):
    trek = get_owned_trek(trek_id)
    if trek.status == TREK_STATUS_COMPLETED:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "Cannot modify slots for a completed trek.",
                }
            ),
            400,
        )

    data = request.get_json(silent=True) or {}
    raw_slots = data.get("available_slots")
    if isinstance(raw_slots, bool) or raw_slots is None or raw_slots == "":
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "available_slots must be a valid integer.",
                }
            ),
            400,
        )

    try:
        available_slots = int(raw_slots)
    except (TypeError, ValueError):
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "available_slots must be a valid integer.",
                }
            ),
            400,
        )

    max_slots = trek.total_slots - trek.booked_count
    if available_slots < 0 or available_slots > max_slots:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": f"Available slots must be between 0 and {max_slots}.",
                }
            ),
            400,
        )

    trek.available_slots = available_slots
    db.session.commit()
    invalidate_trek_caches()
    return jsonify(_build_trek_detail(trek)), 200


@staff_bp.patch("/treks/<int:trek_id>/status")
@staff_required
def update_status(trek_id: int):
    trek = get_owned_trek(trek_id)
    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").strip()

    allowed = STATUS_TRANSITIONS.get(trek.status, ())
    if new_status not in allowed:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": f"Invalid status transition from '{trek.status}' to '{new_status}'.",
                }
            ),
            400,
        )

    trek.status = new_status
    if new_status == TREK_STATUS_COMPLETED:
        # Completing a trek finalizes all active bookings and closes remaining capacity atomically.
        trek.available_slots = 0
        for booking in trek.bookings:
            if booking.status == BOOKING_STATUS_BOOKED:
                booking.status = BOOKING_STATUS_COMPLETED

    db.session.commit()
    invalidate_trek_caches()
    return jsonify(_build_trek_detail(trek)), 200


@staff_bp.patch("/treks/<int:trek_id>/participants/<int:booking_id>/cancel")
@staff_required
def cancel_participant(trek_id: int, booking_id: int):
    trek = get_owned_trek(trek_id)
    booking = db.session.get(Booking, booking_id)

    if booking is None or booking.trek_id != trek.id:
        return (
            jsonify(
                {
                    "error": "Not Found",
                    "message": "Participant booking not found for this trek.",
                }
            ),
            404,
        )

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

    booking.status = BOOKING_STATUS_CANCELLED
    booking.cancelled_at = utcnow()
    if booking.payment_status == PAYMENT_STATUS_PAID:
        booking.payment_status = PAYMENT_STATUS_REFUNDED
    # Cap restored slots at total_slots in case capacity was reduced after booking.
    trek.available_slots = min(trek.total_slots, (trek.available_slots or 0) + 1)

    db.session.commit()
    invalidate_trek_caches()
    return jsonify(_build_trek_detail(trek)), 200
