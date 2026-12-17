from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.public import public_bp
from routes.staff import staff_bp
from routes.user import user_bp

__all__ = ["auth_bp", "admin_bp", "staff_bp", "user_bp", "public_bp"]
