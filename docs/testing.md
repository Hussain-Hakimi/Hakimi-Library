# Testing and verification

## Frontend

```powershell
cd frontend
npm ci
npm run typecheck
npm run test
npm run build
```

## Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py makemigrations --check --dry-run
python manage.py test
python manage.py check --deploy
```

GitHub Actions runs these checks on pull requests and `master` pushes using Python 3.12 and Node 24.
