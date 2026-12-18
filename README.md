# MediQuad --- Complete Project & Developer Guide

> Repository: https://github.com/Spicy-coder2/MediQuad-

This guide documents the current Flask, MongoDB, and browser-based
implementation in the repository. It explains the architecture, setup,
configuration, database, authentication, API, testing, troubleshooting,
and development workflow.

## 1. Project overview

MediQuad is a learning/development patient-management application built
with Python, Flask, MongoDB, PyMongo, HTML, CSS, and browser JavaScript.

Current features: - Doctor login and logout. - Patient create, read,
update, delete, and search. - Patient medical-history entries. -
Dashboard counts. - Doctor profile directory. - Printable patient
report.

This is not a certified clinical system. Do not use real patient
information until security, privacy, legal, and clinical requirements
have been independently reviewed and implemented.

## 2. How the application works

The application has three layers:

1.  **Frontend:** the browser displays the page and collects user input.
2.  **Backend:** Flask receives HTTP requests, authenticates the doctor,
    validates data, and runs application logic.
3.  **Database:** MongoDB stores doctors, patients, sessions, and
    medical-history entries.

Example patient-registration flow:

1.  The doctor fills out the form in `templates/index.html`.
2.  JavaScript reads the values and sends JSON using `fetch()`.
3.  Flask receives `POST /api/patients`.
4.  The patient route checks the bearer token and validates the input.
5.  PyMongo inserts a document into MongoDB.
6.  Flask returns JSON.
7.  JavaScript refreshes the patient list.

The browser never connects directly to MongoDB.

``` text
Browser (HTML/CSS/JavaScript)
        |
        | HTTP + JSON
        v
Flask application (run.py)
        |
        +-- Page routes
        +-- Authentication routes
        +-- Patient routes
        +-- Records/history routes
        +-- Health routes
        |
        v
PyMongo / MongoDatabase
        |
        v
MongoDB
  doctors | patients | sessions | medical_history
```

## 3. Project structure

``` text
MediQuad-/
|-- backend/
|   |-- __init__.py
|   |-- config/
|   |   |-- __init__.py
|   |   |-- settings.py
|   |-- database/
|   |   |-- __init__.py
|   |   |-- connection.py
|   |   |-- indexes.py
|   |-- routes/
|       |-- __init__.py
|       |-- auth.py
|       |-- health.py
|       |-- pages.py
|       |-- patients.py
|       |-- records.py
|-- static/
|   |-- style.css
|-- templates/
|   |-- index.html
|-- create_doctor.py
|-- legacy_app.py
|-- requirements.txt
|-- run.py
|-- .env.example
|-- .gitignore
```

### Important files

  -----------------------------------------------------------------------
  File                                Purpose
  ----------------------------------- -----------------------------------
  `run.py`                            Calls `create_app()` and starts the
                                      Flask development server.

  `backend/__init__.py`               Application factory, MongoDB setup,
                                      blueprint registration, and error
                                      handlers.

  `backend/config/settings.py`        Loads `.env` and defines app
                                      configuration.

  `backend/database/connection.py`    Creates the PyMongo client and
                                      selects the database.

  `backend/database/indexes.py`       Defines indexes for doctors,
                                      patients, history, and sessions.

  `backend/routes/pages.py`           Serves the main page at `/`.

  `backend/routes/health.py`          Process and database health checks.

  `backend/routes/auth.py`            Login, logout, current-doctor
                                      endpoint, and token validation.

  `backend/routes/patients.py`        Patient creation, listing/search,
                                      editing, and deletion.

  `backend/routes/records.py`         Dashboard statistics, doctor
                                      profiles, and medical history.

  `templates/index.html`              Main HTML, forms, inline styles,
                                      and browser JavaScript.

  `static/style.css`                  Static stylesheet referenced by the
                                      template.

  `create_doctor.py`                  Interactive utility for creating a
                                      doctor account.

  `legacy_app.py`                     Earlier implementation retained in
                                      the repository; current startup
                                      uses `run.py`.

  `requirements.txt`                  Python dependency list.

  `.env.example`                      Example environment configuration
                                      without real credentials.
  -----------------------------------------------------------------------

## 4. Frontend

The current project does not use a separate React, Vue, or Node frontend
build. Flask serves `templates/index.html`.

The page contains: - Doctor login form. - Patient registration/edit
form. - Patient search and list. - Dashboard statistics. -
Medical-history form and list. - Doctor profiles. - Printable patient
report. - Logout button.

The template loads `static/style.css` using Flask's
`url_for('static', filename='style.css')`. It also contains inline CSS.

JavaScript in the template: - Sends API requests with `fetch()`. -
Encodes request bodies as JSON. - Adds `Authorization: Bearer <token>`
for protected routes. - Stores the session token in browser
`sessionStorage`. - Updates the patient list, dashboard, history, and
printable report.

## 5. Backend and application startup

`run.py` is the current entry point. It imports `create_app()` from
`backend`, creates the Flask app, and runs it using the configured host,
port, and debug setting.

**Start with `python run.py`. There is no `app.py` entry point in the
current repository.**

`backend/__init__.py` defines `create_app()`. It: 1. Creates Flask with
the project's template and static directories. 2. Loads configuration.
3. Creates `MongoDatabase`. 4. Registers the database objects in Flask's
application extensions. 5. Registers the page, health, auth, patient,
and records blueprints. 6. Defines JSON 404 and 500 handlers.

Blueprints group related routes into separate modules.

## 6. Configuration

Configuration lives in `backend/config/settings.py`. The project loads a
root `.env` file using `python-dotenv`.

  Variable          Purpose                      Development example
  ----------------- ---------------------------- ------------------------------
  `MONGO_URI`       MongoDB connection URI       `mongodb://localhost:27017/`
  `MONGO_DB_NAME`   Database name                `patient_system`
  `SECRET_KEY`      Flask secret key             A unique random secret
  `PORT`            Server port                  `5000`
  `FLASK_DEBUG`     Debug mode when set to `1`   `0`

The code includes local-development defaults. Do not rely on the
development secret in a deployed environment. Set a unique secret and a
protected database URI through environment variables.

## 7. MongoDB database

`backend/database/connection.py` defines `MongoDatabase`. It creates a
`MongoClient`, selects the configured database, registers the client
with Flask, and provides a `ping()` method.

PyMongo connects lazily. Creating a client alone does not prove that
MongoDB is reachable; the database health endpoint performs a ping.

### Collections used

  -----------------------------------------------------------------------
  Collection                          Purpose
  ----------------------------------- -----------------------------------
  `doctors`                           Doctor profile and password-hash
                                      documents.

  `patients`                          Patient demographics and
                                      clinical-summary fields.

  `sessions`                          Hashed bearer tokens, doctor IDs,
                                      and expiry dates.

  `medical_history`                   Dated history entries linked to
                                      patient and doctor IDs.
  -----------------------------------------------------------------------

MongoDB creates collections when data is first inserted unless they have
been created explicitly.

### Patient fields

The patient route stores fields such as `patient_code`, `doctor_id`,
`name`, `age`, `gender`, `phone`, `blood`, `diagnosis`, `notes`,
`created_at`, and `updated_at`. MongoDB also assigns `_id`.

### Medical-history fields

History entries contain `patient_id`, `doctor_id`, `date`, `entry_type`,
`details`, and `created_at`.

Accepted entry types in the current backend: - `Condition` -
`Medication` - `Treatment` - `Allergy` - `Clinical note`

Dates must use `YYYY-MM-DD`.

### Indexes

`backend/database/indexes.py` defines: - Unique doctor usernames. -
Patient indexes by doctor and creation order, name, or phone. - Medical
history index by patient and date. - Unique session-token hashes. - A
TTL index for session expiry.

**Important:** The current application factory does not call
`create_indexes()` automatically. To create these indexes manually after
configuring the intended database, run from the project root:

``` bash
python -c "from run import app; from backend.database.indexes import create_indexes; create_indexes(app.extensions['mongo_database'].db); print('Indexes created')"
```

## 8. Authentication

Authentication is implemented in `backend/routes/auth.py`.

The doctor-creation script uses Werkzeug `generate_password_hash()` to
store a password hash. Login uses `check_password_hash()` to verify the
submitted password.

Login flow: 1. Browser sends username and password to `POST /api/login`.
2. Backend finds the doctor by username. 3. Backend verifies the
password hash. 4. Backend creates a random session token. 5. Backend
stores the SHA-256 hash of the token in `sessions`. 6. Backend returns
the original token to the browser. 7. Browser stores the token in
`sessionStorage`. 8. Protected requests send
`Authorization: Bearer <token>`.

The current session lifetime is eight hours. The authentication
decorator checks that a session exists and has not expired. MongoDB TTL
cleanup is asynchronous; expired sessions are also rejected by the
backend when used.

### Create a doctor account

Run:

``` bash
python create_doctor.py
```

The script asks for full name, specialty, username, password, and
confirmation. It requires all fields, checks that passwords match,
requires at least 12 characters, checks for an existing username,
generates a doctor code, hashes the password, and inserts the doctor.

**There is no automatic doctor seed in the current `create_app()`
implementation.** The login page displays a demo-login hint, but a new
database does not automatically receive that doctor. Create an account
with `python create_doctor.py`.

## 9. API reference

All API blueprints are registered with the `/api` prefix.

### Page and health

  Method   Endpoint                 Auth?   Purpose
  -------- ------------------------ ------- ----------------------
  GET      `/`                      No      Render main page.
  GET      `/api/health`            No      Check Flask process.
  GET      `/api/health/database`   No      Ping MongoDB.

### Authentication

  -----------------------------------------------------------------------
  Method            Endpoint          Auth?             Purpose
  ----------------- ----------------- ----------------- -----------------
  POST              `/api/login`      No                Verify doctor
                                                        credentials and
                                                        create session.

  POST              `/api/logout`     Yes               Delete current
                                                        session.

  GET               `/api/me`         Yes               Return current
                                                        doctor profile.
  -----------------------------------------------------------------------

### Patients

  ------------------------------------------------------------------------------------
  Method            Endpoint                       Auth?             Purpose
  ----------------- ------------------------------ ----------------- -----------------
  GET               `/api/patients`                Yes               List current
                                                                     doctor's
                                                                     patients.

  GET               `/api/patients?q=term`         Yes               Search by name,
                                                                     phone, diagnosis,
                                                                     or patient code.

  POST              `/api/patients`                Yes               Create patient.

  PUT               `/api/patients/<patient_id>`   Yes               Update patient.

  DELETE            `/api/patients/<patient_id>`   Yes               Delete patient.
  ------------------------------------------------------------------------------------

Patient creation requires name, phone, and age from 0 to 120. Update
validates those fields when supplied.

### Dashboard, doctors, and history

  --------------------------------------------------------------------------------------------
  Method            Endpoint                               Auth?             Purpose
  ----------------- -------------------------------------- ----------------- -----------------
  GET               `/api/stats`                           Yes               Patient, doctor,
                                                                             and history
                                                                             counts.

  GET               `/api/doctors`                         Yes               List doctor
                                                                             profile
                                                                             information.

  GET               `/api/patients/<patient_id>/history`   Yes               List history for
                                                                             an owned patient.

  POST              `/api/patients/<patient_id>/history`   Yes               Add history to an
                                                                             owned patient.
  --------------------------------------------------------------------------------------------

Protected requests must include:

``` http
Authorization: Bearer YOUR_SESSION_TOKEN
```

Never publish a real session token.

## 10. Install and run locally

### Requirements

-   Python 3.10 or newer.
-   pip.
-   MongoDB Community Server locally, or a MongoDB Atlas cluster.
-   Git if cloning the repository.

### Clone

``` bash
git clone https://github.com/Spicy-coder2/MediQuad-.git
cd MediQuad-
```

If you already have the project folder, change into that folder instead.

### Create a virtual environment

macOS/Linux:

``` bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

``` powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

### Install packages

``` bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The current dependency ranges are listed in `requirements.txt` and
include Flask, PyMongo, dnspython, Werkzeug, python-dotenv, Pydantic,
and pytest.

### Create `.env`

macOS/Linux:

``` bash
cp .env.example .env
```

Windows PowerShell:

``` powershell
Copy-Item .env.example .env
```

A local development configuration looks like:

``` dotenv
MONGO_URI=mongodb://localhost:27017/
MONGO_DB_NAME=patient_system
SECRET_KEY=replace-with-a-long-random-secret
PORT=5000
FLASK_DEBUG=0
```

For Atlas, replace `MONGO_URI` with your own connection string and
configure the Atlas database user and network access. Never commit
`.env` or share its contents.

### Start MongoDB

If using local MongoDB, start its service. If using Atlas, ensure the
cluster is available, the database user has permissions, and your
current IP is allowed.

### Create a doctor and run

``` bash
python create_doctor.py
python run.py
```

Open:

``` text
http://127.0.0.1:5000
```

Sign in with the account you just created. Stop the Flask server with
`Control + C`.

## 11. Test the application

Check the Flask process:

``` text
http://127.0.0.1:5000/api/health
```

Check MongoDB connectivity:

``` text
http://127.0.0.1:5000/api/health/database
```

Then test with fictional data: 1. Sign in. 2. Create a test patient. 3.
Confirm the patient appears. 4. Search for the patient. 5. Edit a field.
6. Add a medical-history entry. 7. Confirm history appears. 8. Check
dashboard counts. 9. Generate a printable report. 10. Log out and sign
in again.

`pytest` is listed as a dependency. Run `pytest` if tests are present or
after you add them. The current tracked file list does not include a
dedicated test suite, so a successful test run is not guaranteed.

## 12. Troubleshooting

### `ModuleNotFoundError`

Activate the virtual environment and reinstall dependencies:

``` bash
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows, use the PowerShell activation command above.

### `python app.py` does not work

Use the current entry point:

``` bash
python run.py
```

### MongoDB connection failure

Check that MongoDB is running or Atlas is available, `MONGO_URI` is
correct, Atlas IP access is configured, and the database user has
permission. Use `/api/health/database` to test connectivity.

### Login fails

Confirm that a doctor document exists in the database selected by
`.env`. Create one using `python create_doctor.py`. Confirm username and
password. A demo hint in the login page does not mean a demo doctor has
been inserted.

### Port 5000 is already in use

On macOS/Linux:

``` bash
lsof -nP -iTCP:5000 -sTCP:LISTEN
```

Identify the process before stopping it, or set a different `PORT` in
`.env`.

### 404 / Resource not found

Check the URL, HTTP method, server status, blueprint registration, and
route prefix. Patient API routes are under `/api/patients`.

### Browser does not show changes

Save the file, refresh the page, inspect the browser developer console,
check Flask Terminal output, and restart Flask if necessary.

## 13. Current limitations to understand

These are observations about the current code, not claims about future
versions:

1.  `create_app()` does not automatically create a demo doctor.
2.  `create_indexes()` is defined but is not called by the application
    factory.
3.  The current patient delete route deletes the patient document but
    does not delete associated `medical_history` documents.
4.  `/api/doctors` returns profile fields for all doctor documents.
    Review whether that is appropriate for the intended environment.
5.  The doctor count in dashboard statistics is global; patient count is
    scoped to the logged-in doctor.
6.  The browser stores the bearer token in `sessionStorage`; review the
    security implications before production use.
7.  `python run.py` starts Flask's development server. Use a production
    WSGI server and appropriate TLS/reverse-proxy configuration for
    deployment.
8.  This project is not a certified clinical system.

## 14. Security checklist before deployment

Before using this application outside a local learning environment:

-   Use a unique, strong secret key stored securely.
-   Use HTTPS.
-   Do not expose MongoDB publicly.
-   Use least-privilege database credentials.
-   Review token storage, expiry, revocation, and session handling.
-   Add appropriate CSRF protections where applicable.
-   Add authorization tests for every data route.
-   Review doctor-profile visibility and global statistics.
-   Decide how patient deletion should handle related history.
-   Add audit logging for sensitive access and changes.
-   Encrypt backups and test restoration.
-   Define retention and deletion policies.
-   Validate and limit all input.
-   Add automated and security tests.
-   Obtain appropriate privacy, legal, and clinical review.

Do not use real patient information until these requirements have been
addressed.

## 15. Git workflow

From the project root, after making changes:

``` bash
git status
git add .
git commit -m "Describe your changes"
git push
```

List tracked files:

``` bash
git ls-files
```

Check the remote:

``` bash
git remote -v
```

Current repository:

``` text
https://github.com/Spicy-coder2/MediQuad-.git
```

Keep `.env`, virtual environments, caches, and real patient information
out of Git.

## 16. Recommended learning order

Study the project in this order:

1.  `run.py` --- how the server starts.
2.  `backend/__init__.py` --- how Flask is assembled.
3.  `backend/config/settings.py` --- configuration.
4.  `backend/database/connection.py` --- MongoDB connection.
5.  `backend/routes/pages.py` --- how the HTML page is served.
6.  `templates/index.html` --- forms and JavaScript.
7.  `backend/routes/auth.py` --- login and bearer-token protection.
8.  `backend/routes/patients.py` --- patient CRUD and search.
9.  `backend/routes/records.py` --- dashboard, doctors, and medical
    history.
10. `backend/routes/health.py` --- health checks.
11. `backend/database/indexes.py` --- database indexes.
12. `create_doctor.py` --- doctor account creation.

For every feature, trace:

**Browser action → JavaScript `fetch()` → Flask route → authentication
and validation → PyMongo operation → JSON response → browser update.**

This is the central connection between the frontend, backend, and
database in MediQuad.

------------------------------------------------------------------------

## Project links

-   GitHub: https://github.com/Spicy-coder2/MediQuad-
-   Entry point: `run.py`
-   Frontend: `templates/index.html`
-   Backend: `backend/`
