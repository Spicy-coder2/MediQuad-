import os
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps

from bson import ObjectId
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, make_response
from pymongo import MongoClient, ASCENDING, DESCENDING
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-development-secret")
app.config["JSON_SORT_KEYS"] = False

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB_NAME = os.environ.get("MONGO_DB_NAME", "patient_system")
client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
db = client[MONGO_DB_NAME]

doctors = db.doctors
patients = db.patients
sessions = db.sessions
medical_history = db.medical_history

def oid(value):
    try:
        return ObjectId(value)
    except Exception:
        return None

def serialize_patient(doc):
    return {
        "id": str(doc["_id"]),
        "patient_code": doc.get("patient_code", "P-" + str(doc["_id"])[-6:].upper()),
        "name": doc.get("name", ""),
        "age": doc.get("age", 0),
        "gender": doc.get("gender", "Other"),
        "phone": doc.get("phone", ""),
        "blood": doc.get("blood", ""),
        "diagnosis": doc.get("diagnosis", ""),
        "notes": doc.get("notes", ""),
        "doctor_id": str(doc.get("doctor_id", "")),
        "created_at": doc.get("created_at", ""),
        "updated_at": doc.get("updated_at", ""),
    }

def serialize_history(doc):
    return {
        "id": str(doc["_id"]),
        "patient_id": str(doc["patient_id"]),
        "date": doc.get("date", ""),
        "entry_type": doc.get("entry_type", ""),
        "details": doc.get("details", ""),
        "doctor_name": doc.get("doctor_name", ""),
    }

def current_doctor():
    token = request.headers.get("Authorization", "").replace("Bearer ", "", 1)
    if not token:
        token = request.args.get("token", "")
    if not token:
        return None, None
    session = sessions.find_one({"token": token})
    if not session or session["expires_at"] < datetime.now(timezone.utc):
        return None, token
    doctor = doctors.find_one({"_id": session["doctor_id"]})
    return doctor, token

def auth_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        doctor, token = current_doctor()
        if not doctor:
            return jsonify({"error": "Not signed in"}), 401
        request.doctor = doctor
        request.auth_token = token
        return fn(*args, **kwargs)
    return wrapper

def seed_demo_data():
    if doctors.count_documents({}) == 0:
        doctor_id = doctors.insert_one({
            "username": "doctor",
            "password_hash": generate_password_hash("doctor123"),
            "full_name": "Dr. Anna Weber",
            "specialty": "Cardiologist",
            "doctor_code": "DR-2041",
            "created_at": datetime.now(timezone.utc),
        }).inserted_id
        patients.insert_many([
            {"name":"Maria Keller","age":54,"gender":"Female","phone":"+49 89 555 0101",
             "blood":"A+","diagnosis":"Hypertension","notes":"Review in 4 weeks.",
             "doctor_id":doctor_id,"created_at":datetime.now(timezone.utc),"updated_at":datetime.now(timezone.utc)},
            {"name":"Jonas Huber","age":37,"gender":"Male","phone":"+49 89 555 0142",
             "blood":"O-","diagnosis":"Arrhythmia","notes":"ECG scheduled.",
             "doctor_id":doctor_id,"created_at":datetime.now(timezone.utc),"updated_at":datetime.now(timezone.utc)}
        ])
        app.logger.warning("Demo account created: doctor / doctor123. Change it before deployment.")

with app.app_context():
    # Create indexes used by lookups and session validation.
    doctors.create_index([("username", ASCENDING)], unique=True)
    patients.create_index([("name", ASCENDING)])
    patients.create_index([("phone", ASCENDING)])
    medical_history.create_index([("patient_id", ASCENDING), ("date", DESCENDING)])
    sessions.create_index([("token", ASCENDING)], unique=True)
    sessions.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)
    seed_demo_data()

@app.get("/")
def index():
    return render_template("index.html")

@app.post("/api/login")
def login():
    body = request.get_json(silent=True) or {}
    doc = doctors.find_one({"username": str(body.get("username", "")).strip()})
    if not doc or not check_password_hash(doc.get("password_hash", ""), str(body.get("password", ""))):
        return jsonify({"error": "Incorrect username or password."}), 401
    token = secrets.token_urlsafe(36)
    sessions.insert_one({
        "token": token, "doctor_id": doc["_id"],
        "expires_at": datetime.now(timezone.utc) + timedelta(hours=8)
    })
    return jsonify({"token": token, "doctor": {
        "name": doc["full_name"], "specialty": doc["specialty"], "code": doc["doctor_code"]
    }})

@app.post("/api/logout")
@auth_required
def logout():
    sessions.delete_one({"token": request.auth_token})
    return jsonify({"ok": True})

@app.get("/api/me")
@auth_required
def me():
    d = request.doctor
    return jsonify({"name": d["full_name"], "specialty": d["specialty"], "code": d["doctor_code"]})

@app.get("/api/patients")
@auth_required
def list_patients():
    q = request.args.get("q", "").strip()
    query = {}
    if q:
        rx = {"$regex": re_escape(q), "$options": "i"}
        query = {"$or": [{"name":rx},{"phone":rx},{"diagnosis":rx},{"patient_code":rx}]}
    rows = list(patients.find(query).sort("_id", DESCENDING))
    result = []
    for p in rows:
        item = serialize_patient(p)
        item["patient_code"] = p.get("patient_code", "P-" + str(p["_id"])[-6:].upper())
        item["id"] = str(p["_id"])
        result.append(item)
    return jsonify(result)

def re_escape(value):
    import re
    return re.escape(value)

@app.post("/api/patients")
@auth_required
def create_patient():
    b = request.get_json(silent=True) or {}
    err = validate_patient(b)
    if err:
        return jsonify({"error": err}), 400
    now = datetime.now(timezone.utc)
    doc = {
        "name": b["name"].strip(), "age": int(b["age"]),
        "gender": b.get("gender", "Other"), "phone": b["phone"].strip(),
        "blood": b.get("blood", ""), "diagnosis": b.get("diagnosis", ""),
        "notes": b.get("notes", ""), "doctor_id": request.doctor["_id"],
        "created_at": now, "updated_at": now
    }
    result = patients.insert_one(doc)
    doc["_id"] = result.inserted_id
    doc["patient_code"] = "P-" + str(result.inserted_id)[-6:].upper()
    patients.update_one({"_id": result.inserted_id}, {"$set": {"patient_code": doc["patient_code"]}})
    return jsonify(serialize_patient(doc)), 201

@app.put("/api/patients/<patient_id>")
@auth_required
def update_patient(patient_id):
    b = request.get_json(silent=True) or {}
    err = validate_patient(b)
    if err:
        return jsonify({"error": err}), 400
    patient_oid = oid(patient_id)
    if not patient_oid:
        return jsonify({"error": "Patient not found"}), 404
    result = patients.update_one({"_id": patient_oid}, {"$set": {
        "name": b["name"].strip(), "age": int(b["age"]),
        "gender": b.get("gender", "Other"), "phone": b["phone"].strip(),
        "blood": b.get("blood", ""), "diagnosis": b.get("diagnosis", ""),
        "notes": b.get("notes", ""), "updated_at": datetime.now(timezone.utc)
    }})
    if not result.matched_count:
        return jsonify({"error": "Patient not found"}), 404
    return jsonify(serialize_patient(patients.find_one({"_id": patient_oid})))

@app.delete("/api/patients/<patient_id>")
@auth_required
def delete_patient(patient_id):
    patient_oid = oid(patient_id)
    if not patient_oid:
        return jsonify({"error": "Patient not found"}), 404
    result = patients.delete_one({"_id": patient_oid})
    if not result.deleted_count:
        return jsonify({"error": "Patient not found"}), 404
    medical_history.delete_many({"patient_id": patient_oid})
    return jsonify({"ok": True})

@app.get("/api/patients/<patient_id>/history")
@auth_required
def get_history(patient_id):
    patient_oid = oid(patient_id)
    if not patient_oid or not patients.find_one({"_id": patient_oid}):
        return jsonify({"error": "Patient not found"}), 404
    rows = medical_history.find({"patient_id": patient_oid}).sort([("date", DESCENDING), ("_id", DESCENDING)])
    return jsonify([serialize_history(x) for x in rows])

@app.post("/api/patients/<patient_id>/history")
@auth_required
def add_history(patient_id):
    patient_oid = oid(patient_id)
    if not patient_oid or not patients.find_one({"_id": patient_oid}):
        return jsonify({"error": "Patient not found"}), 404
    b = request.get_json(silent=True) or {}
    date = str(b.get("date", "")).strip()
    entry_type = str(b.get("entry_type", "")).strip()
    details = str(b.get("details", "")).strip()
    if not date or not entry_type or not details:
        return jsonify({"error": "Date, entry type and details are required"}), 400
    doc = {
        "patient_id": patient_oid, "date": date, "entry_type": entry_type,
        "details": details, "doctor_name": request.doctor["full_name"],
        "doctor_id": request.doctor["_id"], "created_at": datetime.now(timezone.utc)
    }
    result = medical_history.insert_one(doc)
    doc["_id"] = result.inserted_id
    return jsonify(serialize_history(doc)), 201

@app.get("/api/doctors")
@auth_required
def list_doctors():
    return jsonify([{"name":d["full_name"],"specialty":d["specialty"],"code":d["doctor_code"]}
                    for d in doctors.find({}, {"full_name":1,"specialty":1,"doctor_code":1}).sort("full_name", ASCENDING)])

@app.get("/api/stats")
@auth_required
def stats():
    return jsonify({
        "patients": patients.count_documents({}),
        "doctors": doctors.count_documents({}),
        "history_entries": medical_history.count_documents({})
    })

@app.get("/reports/patient/<patient_id>")
@auth_required
def patient_report(patient_id):
    patient_oid = oid(patient_id)
    patient = patients.find_one({"_id": patient_oid}) if patient_oid else None
    if not patient:
        return "Patient not found", 404
    history = list(medical_history.find({"patient_id": patient_oid}).sort("date", DESCENDING))
    esc = lambda s: str(s or "").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
    history_html = "".join(
        f"<tr><td>{esc(h.get('date'))}</td><td>{esc(h.get('entry_type'))}</td><td>{esc(h.get('details'))}</td></tr>"
        for h in history
    ) or '<tr><td colspan="3">No medical history recorded.</td></tr>'
    page = f"""<!doctype html><html><head><meta charset="utf-8"><title>Patient report</title>
    <style>body{{font:15px Arial,sans-serif;color:#172b40;margin:36px}}h1{{color:#1769aa}}
    table{{width:100%;border-collapse:collapse;margin-top:18px}}td,th{{border:1px solid #ccd8e5;padding:9px;text-align:left}}
    th{{background:#e8f2fb}}.meta{{line-height:1.9}}@media print{{button{{display:none}}}}</style></head>
    <body><button onclick="window.print()">Print report</button><h1>MediCare · Patient report</h1>
    <div class="meta"><b>Name:</b> {esc(patient.get('name'))}<br><b>Age:</b> {patient.get('age','')}<br>
    <b>Gender:</b> {esc(patient.get('gender'))}<br><b>Phone:</b> {esc(patient.get('phone'))}<br>
    <b>Blood group:</b> {esc(patient.get('blood'))}<br><b>Diagnosis:</b> {esc(patient.get('diagnosis'))}<br>
    <b>Notes:</b> {esc(patient.get('notes'))}</div><h2>Medical history</h2>
    <table><thead><tr><th>Date</th><th>Type</th><th>Details</th></tr></thead><tbody>{history_html}</tbody></table>
    </body></html>"""
    return make_response(page)

def validate_patient(b):
    name = str(b.get("name", "")).strip()
    phone = str(b.get("phone", "")).strip()
    try:
        age = int(b.get("age"))
    except (TypeError, ValueError):
        return "Age must be 0-120"
    if not name:
        return "Name is required"
    if age < 0 or age > 120:
        return "Age must be 0-120"
    if not phone:
        return "Phone is required"
    return None

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=os.environ.get("FLASK_DEBUG") == "1")
