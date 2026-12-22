# SummitOps — Trekking Management Application

Full-stack role-based Himalayan trekking management platform built for **Admin**, **Trek Staff (Field Guides)**, and **Trekkers**. It supports public landing statistics, atomic row-locked slot reservations, role-enforced JWT authentication, Redis API caching, CSV booking exports, and scheduled email notifications.

---

## Live Deployment

- **Web App (Frontend):** https://trekking-management-web.vercel.app
- **REST API (Backend):** https://trekking-management-remastered.vercel.app
- **Health Check:** https://trekking-management-remastered.vercel.app/api/health

*(Browser visits to the API root redirect automatically to the live web app.)*

---

## User Roles

- **Admin (`admin`)**: Single seeded system administrator (`flask --app app seed-admin`). Creates and assigns Trek Staff, creates/edits/deletes treks, blacklists or restores users and staff (immediately revoking access with `403` and restoring booked slots on trekker blacklist), views Chart.js analytics on `/api/admin/dashboard`, and triggers reminder/report jobs on demand.
- **Trek Staff (`staff`)**: Created only by the Admin (no self-registration). Manages assigned treks: adjusts available slot capacity safely, transitions trek lifecycle (`Approved -> Open <-> Closed -> Ongoing -> Completed`), inspects participant rosters, and cancels participant bookings.
- **Trekker (`user`)**: Self-registers and signs in via role-verified JWT, browses/filters open treks, completes simulated booking payments, tracks booking history, cancels upcoming bookings (with automatic slot restoration and re-booking support via partial unique index), exports booking history as CSV, and updates profile/password.

---

## Tech Stack

- **Backend:** Python `3.14`, Flask `3.1.3`, PostgreSQL (`psycopg[binary]`), Flask-SQLAlchemy, Flask-Migrate (Alembic), Flask-JWT-Extended, Flask-CORS, Flask-Caching (`RedisCache`, key prefix `mad2_trek:`), Celery + Celery Beat (`celery[redis]`) for local/container async tasks, `python-dotenv`, `gunicorn`.
- **Database & Cache:**
  - **Production:** Vercel Marketplace **Neon Postgres** + **Redis** (`rediss://` single-DB compatible via prefix isolation)
  - **Local:** Docker Compose (`postgres:16-alpine` on `5432`, `redis:7-alpine` DB `/0` Celery & DB `/1` cache on `6379`, `axllent/mailpit` SMTP on `1025` / Web UI `http://localhost:8025`)
- **Frontend:** Vue 3 (`^3.5.13`), Vue Router (`^4.5.0`, history mode with SPA rewrite), Vite (`^6.1.0`), Bootstrap 5 (`^5.3.3`), Chart.js (`^4.6.3`), installable PWA (`manifest.json` + `sw.js`).
- **Concurrency & Data Integrity:** `SELECT ... FOR UPDATE` row locks on trek slot mutations, database `CheckConstraint`s (`total_slots >= 0`, `available_slots >= 0`, `available_slots <= total_slots`), and PostgreSQL partial unique index `uq_active_user_trek_booking` preventing duplicate active bookings while allowing re-booking after cancellation.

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

3. **Configure environment files**:
   - Copy `backend/.env.example` to `backend/.env` and set strong local values for `SECRET_KEY`, `JWT_SECRET_KEY`, `CRON_SECRET`, `DATABASE_URL`, `REDIS_*`, `SMTP_*`, `CORS_ORIGINS`, and `ADMIN_*`.
   - Copy `frontend/.env.example` to `frontend/.env` (`VITE_API_BASE_URL=http://localhost:5000`).
   - Both `.env` files are gitignored. Never commit real credentials.

---

## Running the Application Locally

1. **Start infrastructure via Docker Compose** (from repo root):
   ```powershell
   docker compose up -d postgres redis mailpit
   ```
   - PostgreSQL: `localhost:5432`
   - Redis: `localhost:6379` (`DB /0` Celery broker/results, `DB /1` Flask-Caching)
   - Mailpit: SMTP `localhost:1025`, Web inbox `http://localhost:8025`

2. **Apply database migrations and seed the Admin account**:
   ```powershell
   cd backend
   ..\venv\Scripts\flask.exe --app app db upgrade
   ..\venv\Scripts\flask.exe --app app seed-admin
   ```

3. **Run the application processes** (separate terminals):
   - **Flask Backend API** (`http://localhost:5000`):
     ```powershell
     cd backend
     ..\venv\Scripts\python.exe app.py
     ```
   - **Celery Worker** (required locally for async CSV exports and scheduled jobs; use `--pool=solo` on Windows):
     ```powershell
     cd backend
     ..\venv\Scripts\celery.exe -A celery_app.celery worker --loglevel=info --pool=solo
     ```
   - **Celery Beat** (`Asia/Kolkata` schedule):
     ```powershell
     cd backend
     ..\venv\Scripts\celery.exe -A celery_app.celery beat --loglevel=info
     ```
   - **Vue Frontend Dev Server** (`http://localhost:5173`):
     ```powershell
     cd frontend
     npm run dev
     ```

4. **Frontend Production Build**:
   ```powershell
   cd frontend
   npm run build
   ```

---

## Seeded Admin Account

Run `..\venv\Scripts\flask.exe --app app seed-admin` (from `backend/`) after `db upgrade` to idempotently create the single Admin account from `backend/.env` (or Vercel environment variables in production):

- **Username:** `ADMIN_USERNAME`
- **Email:** `ADMIN_EMAIL`
- **Password:** `ADMIN_PASSWORD`
- **Full Name:** `ADMIN_NAME`

---

## Cloud Deployment (Vercel)

This monorepo deploys as **two separate Vercel projects**:

1. **Backend (`trekking-management-remastered`):**
   - Root Directory: `backend`, Framework Preset: `Flask` (`backend/.python-version` = `3.14`, `backend/vercel.json`)
   - Storage: Neon Postgres (Free) + Redis (Free) via Vercel Marketplace (auto-resolves `DATABASE_URL`/`POSTGRES_URL` and `REDIS_CACHE_URL`/`REDIS_URL`/`*_REDIS_URL`)
   - Required Production Env Vars: `FLASK_ENV=production`, `SECRET_KEY`, `JWT_SECRET_KEY`, `CRON_SECRET`, `CORS_ORIGINS`, `ADMIN_USERNAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_NAME`
   - Optional Cloud SMTP Env Vars (for email delivery/sandbox testing via Mailtrap, Ethereal, Brevo, etc.): `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_USE_TLS=true`, `SMTP_FROM_EMAIL`
   - Bootstrap migrations + idempotent admin seed: `POST /api/cron/bootstrap` with `Authorization: Bearer <CRON_SECRET>`

2. **Frontend (`trekking-management-web`):**
   - Root Directory: `frontend`, Framework Preset: `Vite`, Build Command: `npm run build`, Output Directory: `dist`
   - SPA history-mode rewrite configured in `frontend/vercel.json`
   - Required Env Var: `VITE_API_BASE_URL=https://trekking-management-remastered.vercel.app`

---

## Scheduled & Asynchronous Background Jobs

- **`tasks.reminders.send_daily_trek_reminders`:** Daily at `08:00` IST locally via Celery Beat, or `0 3 * * *` UTC on Vercel Cron (`GET /api/cron/daily-reminders`, guarded by `CRON_SECRET`). Sends reminders for `Booked` treks starting within 24–48 hours.
- **`tasks.reports.send_monthly_activity_report`:** Day `1` of each month at `09:00` IST locally via Celery Beat, or `0 4 1 * *` UTC on Vercel Cron (`GET /api/cron/monthly-report`, guarded by `CRON_SECRET`). Emails the HTML summary (`backend/templates/monthly_report.html`) to the Admin.
- **`tasks.exports.export_user_bookings_csv`:** Triggered via `POST /api/user/bookings/export`.
  - **Local:** Queued via Celery, written to `backend/exports/`, emailed with attachment, and downloaded via Flask.
  - **Vercel (`VERCEL=1`):** Generated statelessly in memory via `io.StringIO`, temporarily cached in Redis (with direct regeneration fallback if expired/unavailable), and streamed cleanly as `text/csv`.

---

## Issues Encountered & Resolutions

1. **`ModuleNotFoundError: No module named 'packaging'` in `kombu.transport.redis` on Python 3.14:** Resolved by pinning `packaging==26.3` in `backend/requirements.txt`.
2. **Celery `prefork` pool incompatibility on Windows:** Resolved by running the local worker with `--pool=solo`.
3. **Stateless serverless CSV exports on Vercel:** Resolved by extracting `build_user_bookings_csv()` using `io.StringIO` with Redis caching and on-demand regeneration fallback when `VERCEL=1`.
4. **Prefixed Vercel Marketplace Redis env var (`*_REDIS_URL`):** Resolved via `_resolve_redis_url()` in `backend/config.py`.
