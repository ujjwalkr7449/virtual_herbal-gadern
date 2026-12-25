# Backend requirements

- Python 3.10 or newer.
- SQLite is used automatically for local development. PostgreSQL 14 or newer is required for deployment.
- Python packages are declared in `requirements.txt`.

From the project root, create and activate a virtual environment, then install and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```

Set `DATABASE_URL` in the backend environment before starting the API. See the root `.env.example` for the required settings.
