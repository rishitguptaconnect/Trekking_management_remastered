from datetime import date

from flask import Blueprint, jsonify

from extensions import cache
from models import (
    ROLE_USER,
    TREK_STATUS_COMPLETED,
    TREK_STATUS_OPEN,
    Trek,
    User,
)

public_bp = Blueprint("public", __name__, url_prefix="/api/public")

PUBLIC_STATS_TTL_SECONDS = 180


def _serialize_public_trek(trek: Trek) -> dict:
    """Serialize strictly non-sensitive trek preview fields (zero user/staff PII)."""
    return {
        "id": trek.id,
        "name": trek.name,
        "location": trek.location,
        "difficulty": trek.difficulty,
        "duration_days": trek.duration_days,
        "total_slots": trek.total_slots,
        "available_slots": trek.available_slots,
        "status": trek.status,
        "start_date": trek.start_date.isoformat() if trek.start_date else None,
        "end_date": trek.end_date.isoformat() if trek.end_date else None,
        "description": trek.description,
    }


@public_bp.get("/stats")
@cache.cached(timeout=PUBLIC_STATS_TTL_SECONDS)
def public_stats():
    today = date.today()
    total_treks = Trek.query.count()
    open_treks = Trek.query.filter_by(status=TREK_STATUS_OPEN).count()
    completed_treks = Trek.query.filter_by(status=TREK_STATUS_COMPLETED).count()
    total_trekkers = User.query.filter_by(
        role=ROLE_USER, is_blacklisted=False
    ).count()

    upcoming_open_treks = (
        Trek.query.filter(
            Trek.status == TREK_STATUS_OPEN,
            Trek.start_date >= today,
        )
        .order_by(Trek.start_date.asc(), Trek.id.asc())
        .limit(4)
        .all()
    )

    return (
        jsonify(
            {
                "total_treks": total_treks,
                "open_treks": open_treks,
                "completed_treks": completed_treks,
                "total_trekkers": total_trekkers,
                "upcoming_open_treks": [
                    _serialize_public_trek(t) for t in upcoming_open_treks
                ],
            }
        ),
        200,
    )
