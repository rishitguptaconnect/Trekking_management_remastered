from functools import wraps
from flask import g, jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from extensions import db
from models import ROLE_ADMIN, ROLE_STAFF, ROLE_USER, User


def role_required(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            identity = get_jwt_identity()
            try:
                user_id = int(identity)
            except (TypeError, ValueError):
                return (
                    jsonify({"error": "Unauthorized", "message": "Invalid token identity."}),
                    401,
                )

            user = db.session.get(User, user_id)
            if user is None:
                return (
                    jsonify({"error": "Unauthorized", "message": "User not found."}),
                    401,
                )

            if user.is_blacklisted:
                return (
                    jsonify(
                        {
                            "error": "Forbidden",
                            "message": "Your account has been blacklisted. Contact the administrator.",
                        }
                    ),
                    403,
                )

            if allowed_roles and user.role not in allowed_roles:
                return (
                    jsonify(
                        {
                            "error": "Forbidden",
                            "message": "You do not have permission to access this resource.",
                        }
                    ),
                    403,
                )

            g.current_user = user
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def admin_required(fn=None):
    decorator = role_required(ROLE_ADMIN)
    return decorator(fn) if fn is not None else decorator


def staff_required(fn=None):
    decorator = role_required(ROLE_STAFF)
    return decorator(fn) if fn is not None else decorator


def user_required(fn=None):
    decorator = role_required(ROLE_USER)
    return decorator(fn) if fn is not None else decorator
