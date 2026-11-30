# CodeAlpha Event Registration System

[![CI](https://github.com/Rytnixx786/CodeAlpha_EventRegistration/actions/workflows/ci.yml/badge.svg)](https://github.com/Rytnixx786/CodeAlpha_EventRegistration/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django 5.2](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![PostgreSQL 17](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)

Event registration REST API built with Django 5.2, Django REST Framework, and PostgreSQL featuring row-locked seat allocation, automatic FIFO waitlist promotion, organizer tools, CSV attendee exports, and JWT authentication.

## Features

- ✅ Event listing, slug/ID detail view, and registration endpoints (`/api/events/`, `/api/events/{id}/register/`)
- ✅ Relational PostgreSQL schema with check constraints and partial unique index on active registrations
- ✅ Attendee self-service: view own bookings (`/api/registrations/me/`), cancel before start time, and re-register later
- ✅ Concurrency-safe booking via `transaction.atomic()` + `select_for_update()` on the event row
- ⭐ Automatic waitlist placement when full and FIFO waitlist-to-confirmed promotion on cancellation
- ⭐ JWT authentication + role permissions (`attendee`, `organizer`, `admin`) + Django Admin panel with inline registrations
- ⭐ Organizer CSV attendee export (`?format=csv`) and console email confirmations (`transaction.on_commit`)
- ⭐ Interactive OpenAPI / Swagger UI (`/api/docs/`), Docker Compose with PostgreSQL 17, and GitHub Actions CI

## Tech Stack

- **Backend:** Python 3.13, Django 5.2 LTS, Django REST Framework
- **Database:** PostgreSQL 17 (`psycopg` v3), SQLite fallback for quick local runs
- **Auth & Docs:** `djangorestframework-simplejwt`, `drf-spectacular` (OpenAPI 3), `django-filter`
- **Testing & Quality:** `pytest`, `pytest-django`, `pytest-cov`, `factory-boy`, `ruff`, `pip-audit`

## Architecture & ERD

```mermaid
erDiagram
    USER ||--o{ EVENT : "organizes"
    USER ||--o{ REGISTRATION : "submits"
    EVENT ||--o{ REGISTRATION : "has"
```

Full column definitions and DB constraints are documented in [docs/erd.md](docs/erd.md).

## Quick Start

### Option 1: Docker Compose (PostgreSQL 17 + Gunicorn)

```bash
docker compose up --build -d
docker compose exec web python manage.py seed_demo
```

Swagger UI runs at `http://localhost:8000/api/docs/` and Django Admin runs at `http://localhost:8000/admin/`.

### Option 2: Local Development

**Windows PowerShell**
```powershell
Copy-Item .env.example .env
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

**macOS / Linux (bash)**
```bash
cp .env.example .env
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

### Demo Credentials (loaded by `seed_demo`)

Demo-only accounts share password `DemoPassword123!`:
- **Admin:** `admin@codealpha.local`
- **Organizers:** `organizer1@codealpha.local`, `organizer2@codealpha.local`
- **Attendees:** `attendee1@codealpha.local` through `attendee8@codealpha.local`

## Environment Variables

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `DJANGO_SETTINGS_MODULE` | `config.settings.dev` | Settings module (`dev`, `prod`, `test`) |
| `DJANGO_SECRET_KEY` | dev fallback | Secret key (`>= 50` chars required in `prod`) |
| `DEBUG` | `False` | Debug toggle |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated hostnames |
| `DATABASE_URL` | `sqlite:///db.sqlite3` | PostgreSQL or SQLite connection URL |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:3000,http://localhost:8000` | Allowed CORS origins |
| `ENABLE_WAITLIST` | `True` | Waitlist excess registrations instead of returning `409 EVENT_FULL` |

## API Reference

See [docs/api.md](docs/api.md), [postman_collection.json](postman_collection.json), and live Swagger UI at `http://localhost:8000/api/docs/`.

```bash
# 1. Log in as an attendee
TOKEN=$(curl -s -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"attendee8@codealpha.local","password":"DemoPassword123!"}' | jq -r .access)

# 2. Browse upcoming tech events
curl -s "http://localhost:8000/api/events/?category=tech&upcoming=true"

# 3. Register for event #1
curl -s -X POST http://localhost:8000/api/events/1/register/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"notes":"Dietary: vegetarian"}'
```

## Running Tests & Quality Checks

```bash
pytest --cov=apps --cov-report=term-missing --cov-fail-under=85
ruff check .
ruff format --check .
python manage.py makemigrations --check --dry-run
```

## Project Structure

```text
CodeAlpha_EventRegistration/
├── .github/workflows/ci.yml
├── apps/
│   ├── accounts/          # Email User model, JWT views, role permissions
│   ├── common/            # Base model, error envelope, health check, seed_demo
│   ├── events/            # Event model, seat-count annotations, filters, CSV export
│   └── registrations/     # Registration model, atomic booking & waitlist promotion
├── config/
│   ├── settings/{base,dev,prod,test}.py
│   ├── urls.py
│   └── wsgi.py
├── docker/entrypoint.sh
├── docs/{api.md,erd.md}
├── tests/
├── Dockerfile
├── docker-compose.yml
├── postman_collection.json
└── README.md
```

---

Built for the **CodeAlpha Backend Development Internship** by [Rytnixx786](https://github.com/Rytnixx786). Released under the [MIT License](LICENSE).
