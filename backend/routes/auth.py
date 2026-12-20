from flask import Blueprint, g, jsonify, request
from flask_jwt_extended import create_access_token

from decorators import role_required
from extensions import db
from models import ROLE_ADMIN, ROLE_STAFF, ROLE_USER, ROLES, User
from utils.cache_utils import invalidate_trek_caches
from utils.responses import json_error

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

ROLE_LABELS = {
    ROLE_USER: "Trekker",
    ROLE_STAFF: "Field Guide",
    ROLE_ADMIN: "Admin",
}


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}

    # Public registration is strictly for trekkers; reject attempts to claim elevated roles.
    requested_role = data.get("role")
    if requested_role is not None and requested_role != ROLE_USER:
        return (
            jsonify(
                {
                    "error": "Forbidden",
                    "message": "Self-registration is restricted to trekkers only.",
                }
            ),
            403,
        )

    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    full_name = (data.get("full_name") or "").strip()
    contact = (data.get("contact") or "").strip() or None
    password = data.get("password") or ""
    confirm_password = data.get("confirm_password") or ""

    field_errors = {}
    if not full_name:
        field_errors["full_name"] = "Full name is required."
    if not username:
        field_errors["username"] = "Username is required."
    if not email:
        field_errors["email"] = "Email address is required."
    elif "@" not in email or "." not in email.split("@")[-1]:
        field_errors["email"] = "Enter a valid email address (e.g. you@example.com)."
    if not password:
        field_errors["password"] = "Password is required."
    elif len(password) < 6:
        field_errors["password"] = "Password must be at least 6 characters long."
    if not confirm_password:
        field_errors["confirm_password"] = "Please confirm your password."
    elif password and password != confirm_password:
        field_errors["confirm_password"] = "Passwords do not match."

    if field_errors:
        first_msg = next(iter(field_errors.values()))
        return json_error(first_msg, status=400, field_errors=field_errors)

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

    user = User(
        username=username,
        email=email,
        full_name=full_name,
        contact=contact,
        role=ROLE_USER,
        is_blacklisted=False,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    invalidate_trek_caches()

    return jsonify(user.to_dict()), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    identifier = (
        data.get("identifier") or data.get("username") or data.get("email") or ""
    ).strip()
    password = data.get("password") or ""

    raw_role = data.get("role")
    requested_role = None
    if raw_role is not None and raw_role != "":
        if not isinstance(raw_role, str) or raw_role.strip().lower() not in ROLES:
            return (
                jsonify(
                    {
                        "error": "Bad Request",
                        "message": "Invalid role selected.",
                    }
                ),
                400,
            )
        requested_role = raw_role.strip().lower()

    if not identifier or not password:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "Identifier (username or email) and password are required.",
                }
            ),
            400,
        )

    user = User.query.filter(
        db.or_(
            db.func.lower(User.username) == identifier.lower(),
            db.func.lower(User.email) == identifier.lower(),
        )
    ).first()

    if user is None or not user.check_password(password):
        return (
            jsonify(
                {
                    "error": "Unauthorized",
                    "message": "Invalid username/email or password.",
                }
            ),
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

    if requested_role and user.role != requested_role:
        selected_label = ROLE_LABELS.get(requested_role, requested_role)
        return (
            jsonify(
                {
                    "error": "Forbidden",
                    "message": (
                        f"This account does not have {selected_label} access. "
                        "Please select the correct role tab and try again."
                    ),
                }
            ),
            403,
        )

    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role},
    )
    return jsonify({"access_token": access_token, "user": user.to_dict()}), 200


@auth_bp.get("/me")
@role_required(ROLE_ADMIN, ROLE_STAFF, ROLE_USER)
def me():
    return jsonify(g.current_user.to_dict()), 200


@auth_bp.post("/logout")
@role_required(ROLE_ADMIN, ROLE_STAFF, ROLE_USER)
def logout():
    return jsonify({"message": "Logged out"}), 200
