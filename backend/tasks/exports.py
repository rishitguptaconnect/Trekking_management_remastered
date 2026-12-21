import csv
import io
from datetime import datetime, timezone
from html import escape
from pathlib import Path

from celery import shared_task
from flask import current_app

from extensions import db
from models import Booking, User
from utils.mailer import send_email

CSV_COLUMNS = [
    "User ID",
    "Trek Name",
    "Location",
    "Difficulty",
    "Booking Status",
    "Booking Date",
    "Trek Start Date",
    "Trek End Date",
]


def build_user_bookings_csv(user_id: int) -> tuple[str, str]:
    """Generate (filename, csv_content) in memory without writing to local disk."""
    user = db.session.get(User, int(user_id))
    if user is None:
        raise ValueError(f"User {user_id} not found.")

    bookings = (
        Booking.query.filter_by(user_id=user.id)
        .order_by(Booking.booking_date.desc(), Booking.id.desc())
        .all()
    )

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    filename = f"bookings_user_{user.id}_{timestamp}.csv"

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(CSV_COLUMNS)

    for booking in bookings:
        trek = booking.trek
        writer.writerow(
            [
                user.id,
                trek.name if trek else "",
                trek.location if trek else "",
                trek.difficulty if trek else "",
                booking.status,
                booking.booking_date.isoformat() if booking.booking_date else "",
                trek.start_date.isoformat() if trek and trek.start_date else "",
                trek.end_date.isoformat() if trek and trek.end_date else "",
            ]
        )

    return filename, buffer.getvalue()


@shared_task(name="tasks.exports.export_user_bookings_csv", ignore_result=False)
def export_user_bookings_csv(user_id: int) -> str:
    user = db.session.get(User, int(user_id))
    if user is None:
        raise ValueError(f"User {user_id} not found.")

    filename, csv_content = build_user_bookings_csv(user_id)
    record_count = max(0, len(csv_content.splitlines()) - 1)

    exports_dir = Path(current_app.config["EXPORTS_DIR"])
    exports_dir.mkdir(parents=True, exist_ok=True)
    file_path = exports_dir / filename
    file_path.write_text(csv_content, encoding="utf-8", newline="")

    subject = "Your Trek Booking History CSV Export is Ready"
    html_body = (
        f"<div style='font-family: Arial, sans-serif; color: #212529;'>"
        f"<h3>Booking Export Complete</h3>"
        f"<p>Hello <strong>{escape(user.full_name)}</strong>,</p>"
        f"<p>Your booking history export (<code>{escape(filename)}</code>) containing "
        f"<strong>{record_count}</strong> record(s) has been generated and attached.</p>"
        f"</div>"
    )
    text_body = (
        f"Hello {user.full_name},\n\n"
        f"Your booking history CSV ({filename}) with {record_count} record(s) is ready."
    )
    send_email(
        user.email,
        subject,
        html_body,
        text_body=text_body,
        attachment_path=str(file_path),
    )

    return filename
