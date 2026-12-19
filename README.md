# Trekking Management Application (TMA-V2)

Trekking Management Application V2 built for the **IITM MAD-II** project. It supports public landing statistics, role-based trek lifecycle management, Redis API caching, asynchronous CSV exports, and scheduled email/Google Chat notifications.

---

## User Roles

- **Admin (`admin`)**: Single seeded system administrator (`seed_admin()`). Creates and assigns Trek Staff, creates/edits/deletes treks, blacklists or unblacklists users and staff, views Chart.js analytics on `/api/admin/dashboard`, and can trigger scheduled demo jobs on demand.
- **Trek Staff (`staff`)**: Created only by the Admin (no self-registration). Manages only assigned treks: adjusts available slots, transitions trek status (`Approved -> Open <-> Closed -> Ongoing -> Completed`), views participant rosters, and cancels participant bookings.
- **Trekker (`user`)**: Self-registers and logs in via JWT, browses/filters open treks, completes simulated booking payments, tracks booking history, cancels upcoming bookings, exports booking history asynchronously as CSV, and edits profile details.

---

## Tech Stack

- **Backend**: Python, Flask, SQLite + Flask-SQLAlchemy, Flask-JWT-Extended, Flask-CORS, Flask-Caching (`RedisCache`, Redis DB `/1`, key prefix `mad2_trek:`, default TTL `120s`, public stats TTL `180s`), Celery + Celery Beat (`celery[redis]`, `redis`, `packaging`) on Redis DB `/0`, `python-dotenv`, Mailpit SMTP (`localhost:1025` / Web UI `http://localhost:8025`), optional Google Chat webhook (`GCHAT_WEBHOOK_URL`).
- **Frontend**: Vue 3 (`^3.5.13`), Vue Router (`^4.5.0`), Vite (`^6.1.0`), Bootstrap 5 (`^5.3.3`), Chart.js (`^4.6.3`), PWA support (`manifest.json` + `sw.js`).

---

## Local Setup & Installation

1. **Create and populate the Python virtual environment** (from the repository root):
   ```powershell
   python -m venv venv
   .\venv\Scripts\pip.exe install -r backend\requirements.txt
   ```

2. **Install frontend dependencies**:
   ```powershell
   cd frontend
   npm install
   ```

3. **Optional environment configuration**:
   `backend/config.py` loads `.env` from the repository root or `backend/.env` with working local defaults (`SQLite` at `backend/trekking.sqlite3`, `CELERY_BROKER_URL=redis://localhost:6379/0`, `CACHE_REDIS_URL=redis://localhost:6379/1`, `SMTP_HOST=localhost`, `SMTP_PORT=1025`, `CELERY_TIMEZONE=Asia/Kolkata`). Set `GCHAT_WEBHOOK_URL` or `CELERY_DEMO_INTERVAL_SECONDS` in `.env` if needed.

---

## Running the Application Locally

Start Redis and Mailpit first, then run the 4 application processes in separate terminals:

1. **Redis (WSL2)** — broker/result backend (`DB /0`) and Flask cache (`DB /1`):
   ```powershell
   wsl -e service redis-server start
   ```

2. **Mailpit (local SMTP capture & Web UI)**:
   - SMTP listens on `localhost:1025`
   - Web inbox UI at `http://localhost:8025`

3. **Flask Backend API** (`http://localhost:5000`, health check `GET /api/health`):
   ```powershell
   cd backend
   ..\venv\Scripts\python.exe app.py
   ```

4. **Celery Worker** (required for async CSV exports and executing scheduled jobs; use `--pool=solo` on Windows):
   ```powershell
   cd backend
   ..\venv\Scripts\celery.exe -A celery_app.celery worker --loglevel=info --pool=solo
   ```

5. **Celery Beat** (runs scheduled jobs in `Asia/Kolkata`):
   ```powershell
   cd backend
   ..\venv\Scripts\celery.exe -A celery_app.celery beat --loglevel=info
   ```

6. **Vue Frontend Dev Server** (`http://localhost:5173`):
   ```powershell
   cd frontend
   npm run dev
   ```

7. **Frontend Production Build**:
   ```powershell
   cd frontend
   npm run build
   ```

---

## Seeded Admin Account

Run `..\venv\Scripts\flask.exe --app app seed-admin` (from `backend/`) after `db upgrade` to idempotently seed the single Admin account from `backend/.env`:

- **Username**: configured via `ADMIN_USERNAME`
- **Email**: configured via `ADMIN_EMAIL`
- **Password**: configured via `ADMIN_PASSWORD`
- **Full Name**: configured via `ADMIN_NAME`

---

## Scheduled & Asynchronous Background Jobs

- `tasks.reminders.send_daily_trek_reminders`: Scheduled daily at `08:00` IST (or every `CELERY_DEMO_INTERVAL_SECONDS` seconds when set `> 0`) to notify trekkers with `Booked` reservations starting within the next 24–48 hours via email (and optional Google Chat webhook).
- `tasks.reports.send_monthly_activity_report`: Scheduled on day `1` of every month at `09:00` IST to email the styled HTML monthly summary (`backend/templates/monthly_report.html`) to the Admin.
- `tasks.exports.export_user_bookings_csv`: Triggered by a Trekker (`POST /api/user/bookings/export`), writes a timestamped CSV to `backend/exports/`, emails a completion notification, and exposes polling/download endpoints.

---

## Issues Encountered & Resolutions

1. **`ModuleNotFoundError: No module named 'packaging'` in `kombu.transport.redis` on Python 3.14**: Resolved by installing `packaging` in the virtual environment and adding it to `backend/requirements.txt`.
2. **Celery `prefork` pool incompatibility on Windows**: Resolved by running the Celery worker with `--pool=solo`.
