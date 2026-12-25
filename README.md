# Contract Manager

A small, complete Django web app for tracking contracts and their expiry dates. It is built as a
portfolio sample: Arabic-first (RTL), responsive, and small enough to read in one sitting.

**Live demo:** https://ibrahemmashhour.pythonanywhere.com — log in with `demo` / `Demo@12345`.

The app answers one question well: **which contract is about to expire, and what do I do about it?**

## Screenshots

| Dashboard | Contract details | Filters |
| --- | --- | --- |
| ![Dashboard](docs/screenshots/home.png) | ![Contract details](docs/screenshots/contract-detail.png) | ![Filters](docs/screenshots/filter.png) |

## Features

- **Authentication** — sign up, log in, log out with Django's built-in auth. Every user only sees
  their own contracts.
- **Contract records** — counterparty, contract type, start date, end date, auto-renewal flag,
  uploaded PDF file and free-text notes.
- **Dashboard with counters** — active contracts, contracts expiring within 30 days, and expired
  contracts, plus the full contract list sorted by the nearest expiry date (live contracts first,
  expired ones at the end).
- **7-day warning** — any contract ending within the next seven days raises a red alert on the
  dashboard and on its own detail page, and its table row is highlighted.
- **Search and filters** — search by counterparty or note text, filter by status, and filter by an
  end-date range. Filters are preserved when you export.
- **Excel export** — one click downloads an `.xlsx` file built with `openpyxl`: right-to-left sheet,
  styled header row, frozen header, auto-filter and readable column widths.
- **Arabic RTL interface** — Bootstrap 5 RTL from a CDN, the Cairo font, and a layout that works on
  phones as well as desktops.
- **Demo data** — a management command creates a demo account and five sample contracts (including
  one that is already expired, one ending in 4 days and one ending in 22 days).

## Tech stack

| Layer | Choice |
| --- | --- |
| Framework | Django 5.2 |
| Database | SQLite (no external service needed) |
| UI | Bootstrap 5.3 RTL + Bootstrap Icons (CDN), Cairo font |
| Excel | openpyxl |
| Static files | WhiteNoise |
| Server | Gunicorn (Docker image included) |

## Run it locally

```bash
git clone https://github.com/ibrahem-mashhour/contract-manager.git
cd contract-manager
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# settings never ship a secret: provide one, and turn debug on for local work
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"
export DJANGO_DEBUG=1

python manage.py migrate
python manage.py seed_demo         # demo account + 5 sample contracts
python manage.py runserver
```

Open http://127.0.0.1:8000 and log in with the demo account.

### Demo account

| Username | Password |
| --- | --- |
| `demo` | `Demo@12345` |

The login page also shows these credentials, so anyone reviewing the app can get in without an
invitation.

## Tests

```bash
python manage.py test
```

The suite covers the status logic (active / expiring / expired / critical), per-user data isolation,
login protection, search and status filters, the Excel export response, and contract creation.

## Deploy

The repo ships with a `Dockerfile` that runs migrations, seeds the demo data and starts Gunicorn on
port 7860, so it runs unchanged on any container host:

```bash
docker build -t contract-manager .
docker run -p 7860:7860 -e DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')" contract-manager
```

For a host that runs Django directly instead of Docker (this is how the live demo is deployed on
PythonAnywhere's free tier):

Set `DJANGO_SECRET_KEY` (and `DJANGO_DEBUG=0`) in the host's environment variables first.

- Build command: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate && python manage.py seed_demo`
- Start command: `gunicorn config.wsgi:application`

On a host with an ephemeral filesystem (Render's free tier, for example), run the migrations and
`seed_demo` in the start command instead of the build command, so the demo data comes back after a
restart.

## Configuration and demo limits

Everything sensitive comes from the environment. Nothing secret lives in the repository.

| Variable | Default | Purpose |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | none | Required when `DJANGO_DEBUG` is off. The app refuses to start without it. |
| `DJANGO_DEBUG` | `0` | Debug is off unless you set it to `1`. |
| `DJANGO_ALLOWED_HOSTS` | `localhost`, `127.0.0.1`, the live demo host, `*.pythonanywhere.com`, `*.onrender.com`, `*.hf.space`, `*.koyeb.app` | Comma-separated host list. |
| `SIGNUP_INVITE_CODE` | empty | Public sign-up stays **closed** while this is empty. Set it to re-open registration, which then requires the matching invite code. |
| `MAX_UPLOAD_SIZE_MB` | `2` | Largest contract PDF accepted. Bigger uploads are rejected by the form. |

The live demo runs with sign-up closed (the `demo` account is the way in) and a 2 MB upload cap, so
nobody can register on the domain or fill the free hosting tier's disk.

## Project structure

```
contract-manager/
├── config/                     # project settings, root URL conf, WSGI/ASGI
├── contracts/
│   ├── models.py               # Contract model + status helpers
│   ├── forms.py                # ContractForm, SignUpForm
│   ├── views.py                # dashboard, CRUD, Excel export
│   ├── urls.py
│   ├── admin.py
│   ├── tests.py
│   ├── management/commands/seed_demo.py
│   ├── templates/contracts/    # base, dashboard, detail, form, delete, login, signup
│   └── static/contracts/css/   # app styles
├── Dockerfile
├── requirements.txt
└── manage.py
```

## How the status is calculated

`Contract.days_left` is the number of days between today and `end_date`.

| Status | Rule |
| --- | --- |
| Expired | `end_date` is before today |
| Expiring soon | 0–30 days left |
| Active | more than 30 days left |
| Critical alert | 0–7 days left |

The thresholds live in `Contract.EXPIRING_SOON_DAYS` and `Contract.CRITICAL_DAYS`, so they are easy
to change in one place.
