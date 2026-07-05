# UniPortal

A multi-role university management system built with Django. Four dashboards (Admin, Faculty, Student, Staff), JWT-authenticated REST API, role-based access control, and a full audit trail — built as a portfolio-grade demonstration of production Django patterns, not a tutorial project.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Django](https://img.shields.io/badge/Django-5.2%20LTS-092E20?logo=django)
![DRF](https://img.shields.io/badge/DRF-3.16-red)
![Tests](https://img.shields.io/badge/tests-42%20passing-brightgreen)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

**Live demo:** _add your deployed URL here after deploying (see Deployment below)_

---

## Features

- **Four roles, one app:** Admin, Faculty, Student, and Staff each get a dedicated dashboard and permission set enforced at the view level.
- **JWT + session auth side by side:** browser pages use Django sessions; `/api/` endpoints use `djangorestframework-simplejwt`.
- **Real seat-limit and duplicate-enrollment enforcement** at the database level (`select_for_update` + `UniqueConstraint`), not just UI checks.
- **Full audit log:** every login, logout, grade change, enrollment, and user CRUD action is recorded with actor, timestamp, and IP address.
- **Admin analytics dashboard** with Chart.js (enrollment-by-course bar chart, grade-distribution pie chart).
- **42 automated tests** covering models, views, permission boundaries, and the REST API.

## Screenshots

_Add screenshots of each dashboard here before publishing:_
- `docs/screenshots/admin-dashboard.png`
- `docs/screenshots/faculty-roster.png`
- `docs/screenshots/student-dashboard.png`
- `docs/screenshots/staff-students.png`

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, Django 5.2 (LTS) |
| API | Django REST Framework + SimpleJWT |
| Database | SQLite (dev) / PostgreSQL (production) |
| Frontend | Django templates, Bootstrap 5, Chart.js |
| Static files | WhiteNoise |
| Deployment | Railway / Render, Gunicorn |

## Installation

```bash
git clone https://github.com/<your-username>/uniportal.git
cd uniportal

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
cp .env.example .env            # then edit .env — set a real SECRET_KEY at minimum

python manage.py migrate
python manage.py seed_data      # creates demo users/courses — see credentials below
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`.

## Default Login Credentials (after `seed_data`)

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | value of `SEED_ADMIN_PASSWORD` in `.env` (default `Admin@12345`) |
| Faculty | `prof_khan` / `prof_ahmed` | `Demo@1234` |
| Student | `ali` / `sara` / `bilal` | `Demo@1234` |
| Staff | `office_jane` | `Demo@1234` |

Re-run `python manage.py seed_data --flush` any time to reset to a clean demo state.

## Running Tests

```bash
python manage.py test              # all 42 tests
python manage.py test courses      # student/faculty/staff module tests
python manage.py test accounts     # admin CRUD + audit log tests
python manage.py test api          # REST API + JWT tests
```

## API Documentation

All endpoints (except token issuance) require `Authorization: Bearer <access_token>`.

| Method | Endpoint | Description | Access |
|---|---|---|---|
| POST | `/api/token/` | Obtain access + refresh token | Any valid user |
| POST | `/api/token/refresh/` | Refresh an access token | Any valid user |
| GET | `/api/courses/` | List all courses | Any authenticated user |
| GET | `/api/enrollments/` | List enrollments (scoped: students see their own, faculty see their courses', admin/staff see all) | Any authenticated user |
| GET | `/api/students/<id>/transcript/` | Full transcript + GPA for a student | The student themself, or admin/staff |

Example:
```bash
curl -X POST http://127.0.0.1:8000/api/token/ \
  -d "username=ali&password=Demo@1234"

curl http://127.0.0.1:8000/api/courses/ \
  -H "Authorization: Bearer <access_token>"
```

## Deployment (Railway)

1. Push this repo to GitHub.
2. On [Railway](https://railway.app), create a new project from your GitHub repo.
3. Add a **PostgreSQL** plugin — Railway will inject `DATABASE_URL` automatically.
4. Set environment variables in Railway's dashboard (see `.env.example` for the full list); at minimum:
   - `SECRET_KEY` (generate with `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`)
   - `DEBUG=False`
   - `ALLOWED_HOSTS=<your-app>.up.railway.app`
5. Railway auto-detects the `Procfile`, which runs migrations + `collectstatic` on release and starts Gunicorn.
6. Once deployed, run the seed command from Railway's shell/CLI if you want demo data: `railway run python manage.py seed_data`.

The same steps work on **Render**: create a Web Service from the repo, add a Postgres instance, set the same environment variables, and use `gunicorn uniportal.wsgi` as the start command.

## Project Structure

```
uniportal/
├── accounts/        # Custom User model, roles, admin user-management CRUD
├── courses/         # Course, Enrollment, Semester, CourseMaterial, student/faculty/admin/staff views
├── grades/          # Grade entry validation
├── announcements/   # Faculty announcements
├── audit/           # AuditLog model, middleware, signals
├── api/             # REST API (DRF + JWT)
├── templates/       # Role-based dashboards, dark sidebar / Bootstrap 5 UI
└── static/          # CSS
```

## License

MIT
