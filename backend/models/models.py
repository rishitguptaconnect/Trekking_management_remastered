from datetime import datetime, timezone
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db

ROLE_ADMIN = "admin"
ROLE_STAFF = "staff"
ROLE_USER = "user"
ROLES = (ROLE_ADMIN, ROLE_STAFF, ROLE_USER)

DIFFICULTY_EASY = "Easy"
DIFFICULTY_MODERATE = "Moderate"
DIFFICULTY_HARD = "Hard"
DIFFICULTIES = (DIFFICULTY_EASY, DIFFICULTY_MODERATE, DIFFICULTY_HARD)

TREK_STATUS_PENDING = "Pending"
TREK_STATUS_APPROVED = "Approved"
TREK_STATUS_OPEN = "Open"
TREK_STATUS_CLOSED = "Closed"
TREK_STATUS_ONGOING = "Ongoing"
TREK_STATUS_COMPLETED = "Completed"
TREK_STATUSES = (
    TREK_STATUS_PENDING,
    TREK_STATUS_APPROVED,
    TREK_STATUS_OPEN,
    TREK_STATUS_CLOSED,
    TREK_STATUS_ONGOING,
    TREK_STATUS_COMPLETED,
)

BOOKING_STATUS_BOOKED = "Booked"
BOOKING_STATUS_CANCELLED = "Cancelled"
BOOKING_STATUS_COMPLETED = "Completed"
BOOKING_STATUSES = (
    BOOKING_STATUS_BOOKED,
    BOOKING_STATUS_CANCELLED,
    BOOKING_STATUS_COMPLETED,
)

PAYMENT_STATUS_PENDING = "Pending"
PAYMENT_STATUS_PAID = "Paid"
PAYMENT_STATUS_REFUNDED = "Refunded"
PAYMENT_STATUSES = (
    PAYMENT_STATUS_PENDING,
    PAYMENT_STATUS_PAID,
    PAYMENT_STATUS_REFUNDED,
)


def utcnow():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "user"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    contact = db.Column(db.String(20), nullable=True)
    role = db.Column(db.String(20), nullable=False, default=ROLE_USER, index=True)
    is_blacklisted = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    bookings = db.relationship(
        "Booking", back_populates="user", lazy=True, cascade="all, delete-orphan"
    )
    assigned_treks = db.relationship(
        "Trek",
        back_populates="assigned_staff",
        foreign_keys="Trek.assigned_staff_id",
        lazy=True,
    )

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self) -> bool:
        return self.role == ROLE_ADMIN

    @property
    def is_staff(self) -> bool:
        return self.role == ROLE_STAFF

    @property
    def is_user(self) -> bool:
        return self.role == ROLE_USER

    @property
    def status_label(self) -> str:
        return "Blacklisted" if self.is_blacklisted else "Active"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "full_name": self.full_name,
            "contact": self.contact,
            "role": self.role,
            "is_blacklisted": self.is_blacklisted,
            "status_label": self.status_label,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Trek(db.Model):
    __tablename__ = "trek"
    __table_args__ = (
        db.CheckConstraint("total_slots >= 0", name="ck_trek_total_slots_non_negative"),
        db.CheckConstraint(
            "available_slots >= 0", name="ck_trek_available_slots_non_negative"
        ),
        db.CheckConstraint(
            "available_slots <= total_slots", name="ck_trek_available_lte_total"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    location = db.Column(db.String(150), nullable=False)
    difficulty = db.Column(db.String(20), nullable=False)
    duration_days = db.Column(db.Integer, nullable=False)
    total_slots = db.Column(db.Integer, nullable=False)
    available_slots = db.Column(db.Integer, nullable=False)
    assigned_staff_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=True, index=True
    )
    status = db.Column(
        db.String(20), nullable=False, default=TREK_STATUS_PENDING, index=True
    )
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    description = db.Column(db.Text, nullable=True)
    instructions = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    assigned_staff = db.relationship(
        "User", back_populates="assigned_treks", foreign_keys=[assigned_staff_id]
    )
    bookings = db.relationship(
        "Booking", back_populates="trek", lazy=True, cascade="all, delete-orphan"
    )

    @property
    def active_bookings(self) -> list:
        # Both Booked and Completed bookings occupy trek capacity; only Cancelled frees a slot.
        return [b for b in self.bookings if b.status != BOOKING_STATUS_CANCELLED]

    @property
    def booked_count(self) -> int:
        return len(self.active_bookings)

    @property
    def is_bookable(self) -> bool:
        return self.status == TREK_STATUS_OPEN and (self.available_slots or 0) > 0

    def to_dict(self, include_staff: bool = True) -> dict:
        data = {
            "id": self.id,
            "name": self.name,
            "location": self.location,
            "difficulty": self.difficulty,
            "duration_days": self.duration_days,
            "total_slots": self.total_slots,
            "available_slots": self.available_slots,
            "booked_count": self.booked_count,
            "is_bookable": self.is_bookable,
            "assigned_staff_id": self.assigned_staff_id,
            "status": self.status,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "description": self.description,
            "instructions": self.instructions,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_staff:
            data["assigned_staff"] = (
                self.assigned_staff.to_dict() if self.assigned_staff else None
            )
        return data


class Booking(db.Model):
    __tablename__ = "booking"
    __table_args__ = (
        db.Index(
            "uq_active_user_trek_booking",
            "user_id",
            "trek_id",
            unique=True,
            postgresql_where=db.text(f"status != '{BOOKING_STATUS_CANCELLED}'"),
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False, index=True
    )
    trek_id = db.Column(
        db.Integer, db.ForeignKey("trek.id"), nullable=False, index=True
    )
    booking_date = db.Column(db.DateTime, nullable=False, default=utcnow)
    status = db.Column(
        db.String(20), nullable=False, default=BOOKING_STATUS_BOOKED, index=True
    )
    payment_status = db.Column(
        db.String(20), nullable=False, default=PAYMENT_STATUS_PAID
    )
    cancelled_at = db.Column(db.DateTime, nullable=True)

    user = db.relationship("User", back_populates="bookings")
    trek = db.relationship("Trek", back_populates="bookings")

    def to_dict(self, include_user: bool = True, include_trek: bool = True) -> dict:
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "trek_id": self.trek_id,
            "booking_date": (
                self.booking_date.isoformat() if self.booking_date else None
            ),
            "status": self.status,
            "payment_status": self.payment_status,
            "cancelled_at": (
                self.cancelled_at.isoformat() if self.cancelled_at else None
            ),
        }
        if include_user:
            data["user"] = self.user.to_dict() if self.user else None
        if include_trek:
            data["trek"] = self.trek.to_dict(include_staff=True) if self.trek else None
        return data
