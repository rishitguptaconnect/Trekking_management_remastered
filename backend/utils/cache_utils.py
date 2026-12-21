import redis
from flask import current_app

from extensions import cache, db
from models import TREK_STATUS_APPROVED, TREK_STATUS_OPEN, Trek

CACHE_TTL_SECONDS = 120


def get_redis_client():
    """Return a short-timeout Redis client for redis:// or rediss:// URLs, or None."""
    redis_url = (current_app.config.get("REDIS_CACHE_URL") or "").strip()
    if not redis_url:
        return None
    try:
        return redis.Redis.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
    except Exception as exc:
        current_app.logger.warning("Redis client init skipped: %s", exc)
        return None


def build_user_treks_cache_key(
    q: str = "",
    difficulty: str = "",
    location: str = "",
    max_duration: int | None = None,
    exact_duration: int | None = None,
) -> str:
    return (
        f"user_treks_catalog:"
        f"q={q.lower()}|"
        f"diff={difficulty}|"
        f"loc={location.lower()}|"
        f"max_dur={max_duration if max_duration is not None else ''}|"
        f"dur={exact_duration if exact_duration is not None else ''}"
    )


def get_cached_user_treks_catalog(
    q: str = "",
    difficulty: str = "",
    location: str = "",
    max_duration: int | None = None,
    exact_duration: int | None = None,
    timeout: int = CACHE_TTL_SECONDS,
) -> dict:
    cache_key = build_user_treks_cache_key(
        q=q,
        difficulty=difficulty,
        location=location,
        max_duration=max_duration,
        exact_duration=exact_duration,
    )

    try:
        cached_payload = cache.get(cache_key)
        if cached_payload is not None:
            return cached_payload
    except Exception as exc:
        current_app.logger.warning("Redis cache read skipped: %s", exc)

    query = Trek.query.filter(
        Trek.status.in_((TREK_STATUS_APPROVED, TREK_STATUS_OPEN))
    )

    if q:
        pattern = f"%{q}%"
        query = query.filter(
            db.or_(Trek.name.ilike(pattern), Trek.location.ilike(pattern))
        )

    if difficulty:
        query = query.filter(Trek.difficulty == difficulty)

    if location:
        query = query.filter(Trek.location.ilike(location))

    if max_duration is not None:
        query = query.filter(Trek.duration_days <= max_duration)

    if exact_duration is not None:
        query = query.filter(Trek.duration_days == exact_duration)

    treks = query.order_by(Trek.start_date.asc(), Trek.id.asc()).all()
    locations = [
        row[0]
        for row in db.session.query(Trek.location)
        .filter(Trek.status.in_((TREK_STATUS_APPROVED, TREK_STATUS_OPEN)))
        .distinct()
        .order_by(Trek.location.asc())
        .all()
        if row[0]
    ]

    payload = {
        "treks": [t.to_dict(include_staff=True) for t in treks],
        "locations": locations,
    }

    try:
        cache.set(cache_key, payload, timeout=timeout)
    except Exception as exc:
        current_app.logger.warning("Redis cache write skipped: %s", exc)

    return payload


def invalidate_trek_caches() -> None:
    """Clear prefixed Flask-Caching keys safely on dual-DB or single-DB Redis (redis:// / rediss://)."""
    try:
        cache_type = (current_app.config.get("CACHE_TYPE") or "").strip()
        if cache_type == "NullCache":
            return

        backend = getattr(cache, "cache", None)
        write_client = getattr(backend, "_write_client", None)
        key_prefix = getattr(backend, "key_prefix", None) or current_app.config.get(
            "CACHE_KEY_PREFIX", "mad2_trek:"
        )

        if write_client is not None and key_prefix:
            keys = list(write_client.scan_iter(match=f"{key_prefix}*"))
            if keys:
                write_client.delete(*keys)
        else:
            cache.clear()
    except Exception as exc:
        current_app.logger.warning("Cache invalidation warning: %s", exc)
