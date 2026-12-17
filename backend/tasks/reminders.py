from datetime import date, timedelta
from html import escape

from celery import shared_task

from models import BOOKING_STATUS_BOOKED, Booking, Trek, User
from utils.mailer import send_email, send_gchat_message


@shared_task(name="tasks.reminders.send_daily_trek_reminders", ignore_result=False)
def send_daily_trek_reminders() -> dict:
    today = date.today()
    window_start = today + timedelta(days=1)
    window_end = today + timedelta(days=2)

    bookings = (
        Booking.query.join(Trek, Booking.trek_id == Trek.id)
        .join(User, Booking.user_id == User.id)
        .filter(
            Booking.status == BOOKING_STATUS_BOOKED,
            User.is_blacklisted.is_(False),
            Trek.start_date >= window_start,
            Trek.start_date <= window_end,
        )
        .all()
    )

    emails_sent = 0
    gchat_sent = 0

    for booking in bookings:
        user = booking.user
        trek = booking.trek
        if user is None or trek is None:
            continue

        instructions = (
            trek.instructions
            or "Carry valid photo ID, hydration, weather-appropriate layers, and arrive 30 minutes early."
        )
        start_str = trek.start_date.isoformat() if trek.start_date else "Upcoming"

        subject = f"Trek Reminder: {trek.name} starts on {start_str}"
        text_body = (
            f"Hello {user.full_name},\n\n"
            f"This is a reminder for your upcoming trek:\n"
            f"- Trek: {trek.name}\n"
            f"- Location: {trek.location}\n"
            f"- Start Date: {start_str}\n"
            f"- Instructions: {instructions}\n\n"
            f"Wishing you a safe and memorable trek!"
        )
        html_body = (
            f"<div style='font-family: Arial, sans-serif; color: #212529;'>"
            f"<h2 style='margin-bottom: 8px;'>Upcoming Trek Reminder</h2>"
            f"<p>Hello <strong>{escape(user.full_name)}</strong>,</p>"
            f"<p>Your booked trek is approaching soon. Here are your details:</p>"
            f"<ul>"
            f"<li><strong>Trek Name:</strong> {escape(trek.name)}</li>"
            f"<li><strong>Location:</strong> {escape(trek.location)}</li>"
            f"<li><strong>Start Date:</strong> {escape(start_str)}</li>"
            f"<li><strong>Instructions:</strong> {escape(instructions)}</li>"
            f"</ul>"
            f"<p>Have a safe and enjoyable trek!</p>"
            f"</div>"
        )

        if send_email(user.email, subject, html_body, text_body=text_body):
            emails_sent += 1

        gchat_text = (
            f"*Trek Reminder* for {user.full_name}: *{trek.name}* "
            f"({trek.location}) starts on *{start_str}*. Instructions: {instructions}"
        )
        if send_gchat_message(gchat_text):
            gchat_sent += 1

    return {
        "window_start": window_start.isoformat(),
        "window_end": window_end.isoformat(),
        "reminders_processed": len(bookings),
        "emails_sent": emails_sent,
        "gchat_sent": gchat_sent,
    }
