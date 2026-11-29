# Development guide

## Prerequisites

- Python 3.12+ (Django compatibility should be confirmed for the selected interpreter)
- Node.js 20+
- npm 10+

## Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Run backend tests with `python manage.py test`.

## Frontend

```powershell
cd frontend
npm install
npm run dev
```

Run `npm run lint`, `npm run typecheck`, and `npm run build` before a release.

## Environment

Copy the repository `.env.example` to `.env`. Never commit `.env`, credentials, PDFs, or object-storage keys.
