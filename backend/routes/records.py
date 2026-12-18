
"""Dashboard, doctor profile, and medical history API routes."""

from datetime import datetime, timezone

from bson import ObjectId
from flask import Blueprint, current_app, jsonify, request

from backend.routes.auth import require_auth

records_bp = Blueprint("records", __name__)


def get_db():
    return current_app.extensions["mongo_database"].db


def find_owned_patient(patient_id):
    """Only return a patient belonging to the logged-in doctor."""
    if not ObjectId.is_valid(patient_id):
        return None

    return get_db().patients.find_one({
        "_id": ObjectId(patient_id),
        "doctor_id": request.doctor["_id"],
    })


# -----------------------------
# DASHBOARD STATISTICS
# -----------------------------

@records_bp.get("/stats")
@require_auth
def statistics():
    db = get_db()
    doctor_id = request.doctor["_id"]

    patient_count = db.patients.count_documents({
        "doctor_id": doctor_id
    })

    doctor_count = db.doctors.count_documents({})

    patient_ids = [
        patient["_id"]
        for patient in db.patients.find(
            {"doctor_id": doctor_id},
            {"_id": 1}
        )
    ]

    history_count = db.medical_history.count_documents({
        "patient_id": {"$in": patient_ids}
    })

    return jsonify({
        "patients": patient_count,
        "doctors": doctor_count,
        "history_entries": history_count,
    }), 200


# -----------------------------
# DOCTOR PROFILES
# -----------------------------

@records_bp.get("/doctors")
@require_auth
def doctor_profiles():
    db = get_db()

    doctors = db.doctors.find(
        {},
        {
            "full_name": 1,
            "specialty": 1,
            "doctor_code": 1,
            "_id": 0,
        }
    )

    results = []

    for doctor in doctors:
        results.append({
            "name": doctor.get("full_name", ""),
            "specialty": doctor.get("specialty", ""),
            "code": doctor.get("doctor_code", ""),
        })

    return jsonify(results), 200


# -----------------------------
# VIEW MEDICAL HISTORY
# -----------------------------

@records_bp.get("/patients/<patient_id>/history")
@require_auth
def get_medical_history(patient_id):
    patient = find_owned_patient(patient_id)

    if not patient:
        return jsonify({"error": "Patient not found."}), 404

    history = get_db().medical_history.find({
        "patient_id": patient["_id"],
        "doctor_id": request.doctor["_id"],
    }).sort("date", -1)

    results = []

    for entry in history:
        results.append({
            "id": str(entry["_id"]),
            "date": entry.get("date", ""),
            "entry_type": entry.get("entry_type", ""),
            "details": entry.get("details", ""),
        })

    return jsonify(results), 200


# -----------------------------
# ADD MEDICAL HISTORY
# -----------------------------

@records_bp.post("/patients/<patient_id>/history")
@require_auth
def add_medical_history(patient_id):
    patient = find_owned_patient(patient_id)

    if not patient:
        return jsonify({"error": "Patient not found."}), 404

    body = request.get_json(silent=True) or {}

    date = str(body.get("date", "")).strip()
    entry_type = str(body.get("entry_type", "")).strip()
    details = str(body.get("details", "")).strip()

    if not date or not entry_type or not details:
        return jsonify({
            "error": "Date, entry type and details are required."
        }), 400

    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return jsonify({
            "error": "Please provide a valid date in YYYY-MM-DD format."
        }), 400

    allowed_types = {
        "Condition",
        "Medication",
        "Treatment",
        "Allergy",
        "Clinical note",
    }

    if entry_type not in allowed_types:
        return jsonify({"error": "Invalid medical history entry type."}), 400

    entry = {
        "patient_id": patient["_id"],
        "doctor_id": request.doctor["_id"],
        "date": date,
        "entry_type": entry_type,
        "details": details,
        "created_at": datetime.now(timezone.utc),
    }

    result = get_db().medical_history.insert_one(entry)

    return jsonify({
        "id": str(result.inserted_id),
        "date": date,
        "entry_type": entry_type,
        "details": details,
    }), 201
