from collections import Counter
from datetime import date, datetime, timedelta, timezone

from celery import shared_task
from flask import current_app, render_template

from extensions import db
from models import (
    BOOKING_STATUS_CANCELLED,
    BOOKING_STATUS_COMPLETED,
    ROLE_ADMIN,
    Booking,
    Trek,
    User,
)
from utils.mailer import send_email


def _resolve_month_bounds(year: int | None = None, month: int | None = None):
    if year is not None and month is not None:
        start_date = date(int(year), int(month), 1)
    else:
        first_of_current = date.today().replace(day=1)
        prev_month_last = first_of_current - timedelta(days=1)
        start_date = prev_month_last.replace(day=1)

    if start_date.month == 12:
        next_month_start = date(start_date.year + 1, 1, 1)
    else:
        next_month_start = date(start_date.year, start_date.month + 1, 1)

    end_date = next_month_start - timedelta(days=1)
    start_dt = datetime(start_date.year, start_date.month, 1, 0, 0, 0)
    next_month_dt = datetime(
        next_month_start.year, next_month_start.month, 1, 0, 0, 0
    )
    return start_date, end_date, start_dt, next_month_dt


@shared_task(name="tasks.reports.send_monthly_activity_report", ignore_result=False)
def send_monthly_activity_report(
    year: int | None = None, month: int | None = None
) -> dict:
    start_date, end_date, start_dt, next_month_dt = _resolve_month_bounds(year, month)
    period_label = start_date.strftime("%B %Y")

    treks_conducted = Trek.query.filter(
        Trek.start_date >= start_date,
        Trek.start_date <= end_date,
    ).count()

    period_bookings = Booking.query.filter(
        Booking.booking_date >= start_dt,
        Booking.booking_date < next_month_dt,
    ).all()

    total_bookings = len(period_bookings)
    completions = sum(
        1 for b in period_bookings if b.status == BOOKING_STATUS_COMPLETED
    )
    cancellations = sum(
        1 for b in period_bookings if b.status == BOOKING_STATUS_CANCELLED
    )

    trek_counts = Counter(b.trek_id for b in period_bookings if b.trek_id is not None)
    top_treks = []
    for trek_id, count in trek_counts.most_common(5):
        trek = db.session.get(Trek, trek_id)
        if trek is not None:
            top_treks.append(
                {
                    "id": trek.id,
                    "name": trek.name,
                    "location": trek.location,
                    "difficulty": trek.difficulty,
                    "status": trek.status,
                    "period_bookings": count,
                }
            )

    user_counts = Counter(b.user_id for b in period_bookings if b.user_id is not None)
    active_users = []
    for uid, count in user_counts.most_common(10):
        user = db.session.get(User, uid)
        if user is not None:
            active_users.append(
                {
                    "id": user.id,
                    "full_name": user.full_name,
                    "email": user.email,
                    "bookings_count": count,
                }
            )

    html_body = render_template(
        "monthly_report.html",
        period_label=period_label,
        start_date=start_date.isoformat(),
        end_date=end_date.isoformat(),
        treks_conducted=treks_conducted,
        total_bookings=total_bookings,
        completions=completions,
        cancellations=cancellations,
        active_users_count=len(user_counts),
        top_treks=top_treks,
        active_users=active_users,
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    )

    admin = User.query.filter_by(role=ROLE_ADMIN).first()
    admin_email = (
        admin.email
        if admin
        else current_app.config.get("ADMIN_EMAIL", "admin@trekking.local")
    )

    subject = f"Monthly Activity Report — {period_label}"
    email_sent = send_email(admin_email, subject, html_body)

    return {
        "period": period_label,
        "recipient": admin_email,
        "treks_conducted": treks_conducted,
        "total_bookings": total_bookings,
        "completions": completions,
        "cancellations": cancellations,
        "active_users_count": len(user_counts),
        "email_sent": email_sent,
    }
