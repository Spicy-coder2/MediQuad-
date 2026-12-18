# MediCare Patient Management System — Flask + MongoDB

This version converts the supplied Express/SQLite project to **Python Flask + MongoDB**.
The original login page, two-column patient entry/list layout, and blue/white styling are retained.
New feature panels are placed below the existing patient form rather than replacing the layout.

## Features
- Doctor login and logout
- Patient create, read, update, delete and search
- Patient medical-history entries
- Doctor profile directory
- Dashboard counts
- Printable patient report

## Requirements
- Python 3.10+
- MongoDB Community Server running locally, or a MongoDB Atlas connection string

## Setup

### 1. Create and activate a virtual environment
Windows:
```powershell
py -m venv .venv
.venv\\Scripts\\activate
```
macOS/Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure MongoDB
Copy `.env.example` to `.env` and set `MONGO_URI` and `MONGO_DB_NAME`.
The app reads environment variables. You can set them in your terminal, or use a local environment loader of your choice.
For local MongoDB, the default URI is `mongodb://localhost:27017/`.

### 4. Start the app
```bash
python app.py
```
Open http://127.0.0.1:5000

## Demo account
On an empty database, the app seeds:
- Username: `doctor`
- Password: `doctor123`

Change/remove demo credentials before deployment. The app creates MongoDB collections and indexes automatically.

## Data collections
- `doctors`
- `patients`
- `sessions` (TTL expiry index)
- `medical_history`

## Notes
- MongoDB stores patient identifiers as ObjectId strings in the browser API.
- Deleting a patient also deletes their medical-history entries.
- This is a development/demo project, not a certified clinical system. Before using real patient data, implement HTTPS, secure secret management, role-based access, audit logging, backups, retention policies, stronger session handling/CSRF protections, and a privacy/security review appropriate to your jurisdiction.
