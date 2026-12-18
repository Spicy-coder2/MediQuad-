# Patient Management System — Milestone 1 foundation

This is a staged modular foundation built from the uploaded project.

## Important migration note

- `legacy_app.py` is the original `app.py`, preserved as a rollback/reference copy.
- `backend/` contains the new application factory, configuration, MongoDB client manager, index definitions and initial Blueprints.
- `templates/index.html` and `static/style.css` are copied unchanged.
- The existing patient/authentication API routes have **not yet been migrated**. Therefore this milestone proves the new application foundation and homepage/health routes; it is not yet a drop-in replacement for the complete original application.
- Keep running `python legacy_app.py` for the existing fully functional application until later milestones migrate all APIs and compatibility is tested. Do not deploy this foundation as the replacement yet.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` with your MongoDB connection string and a strong secret.

## Run the modular foundation

```bash
python run.py
```

Available foundation routes:

- `GET /` — serves the existing frontend page
- `GET /api/health` — application health
- `GET /api/health/database` — MongoDB connectivity check

## Database indexes

Index definitions are in `backend/database/indexes.py`. They are intentionally not run automatically during import. We will add a deliberate initialization command and migrate existing session token storage before enabling the new token-hash index.

## Next milestone

Migrate authentication and patient APIs into Blueprints, services and repositories, enforcing `doctor_id` ownership in every patient and medical-history query. Preserve the existing request/response contracts used by the JavaScript frontend.
