
"""Patient management API routes."""

from datetime import datetime, timezone
from functools import wraps
import re

from bson import ObjectId
from flask import Blueprint, current_app, jsonify, request

from backend.routes.auth import require_auth

patients_bp = Blueprint("patients", __name__)


def get_db():
    return current_app.extensions["mongo_database"].db


def serialize_patient(patient):
    """Convert MongoDB patient document into JSON-friendly data."""
    return {
        "id": str(patient["_id"]),
        "patient_code": patient.get("patient_code", ""),
        "name": patient.get("name", ""),
        "age": patient.get("age", ""),
        "gender": patient.get("gender", ""),
        "phone": patient.get("phone", ""),
        "blood": patient.get("blood", ""),
        "diagnosis": patient.get("diagnosis", ""),
        "notes": patient.get("notes", ""),
    }


def valid_patient_id(patient_id):
    return ObjectId.is_valid(patient_id)


@patients_bp.get("/patients")
@require_auth
def list_patients():
    db = get_db()
    query = request.args.get("q", "").strip()

    filters = {"doctor_id": request.doctor["_id"]}

    if query:
        filters["$or"] = [
            {"name": {"$regex": re.escape(query), "$options": "i"}},
            {"phone": {"$regex": re.escape(query), "$options": "i"}},
            {"diagnosis": {"$regex": re.escape(query), "$options": "i"}},
            {"patient_code": {"$regex": re.escape(query), "$options": "i"}},
        ]

    patients = db.patients.find(filters).sort("created_at", -1)

    return jsonify([serialize_patient(p) for p in patients]), 200


@patients_bp.post("/patients")
@require_auth
def create_patient():
    db = get_db()
    body = request.get_json(silent=True) or {}

    name = str(body.get("name", "")).strip()
    phone = str(body.get("phone", "")).strip()

    if not name or not phone:
        return jsonify({"error": "Patient name and phone are required."}), 400

    try:
        age = int(body.get("age"))
        if age < 0 or age > 120:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"error": "Please enter a valid patient age."}), 400

    now = datetime.now(timezone.utc)

    patient = {
        "patient_code": "P-" + ObjectId().binary.hex()[-8:].upper(),
        "doctor_id": request.doctor["_id"],
        "name": name,
        "age": age,
        "gender": str(body.get("gender", "")).strip(),
        "phone": phone,
        "blood": str(body.get("blood", "")).strip(),
        "diagnosis": str(body.get("diagnosis", "")).strip(),
        "notes": str(body.get("notes", "")).strip(),
        "created_at": now,
        "updated_at": now,
    }

    result = db.patients.insert_one(patient)
    patient["_id"] = result.inserted_id

    return jsonify(serialize_patient(patient)), 201


@patients_bp.put("/patients/<patient_id>")
@require_auth
def update_patient(patient_id):
    if not valid_patient_id(patient_id):
        return jsonify({"error": "Invalid patient ID."}), 400

    db = get_db()
    body = request.get_json(silent=True) or {}

    allowed_fields = [
        "name", "age", "gender", "phone",
        "blood", "diagnosis", "notes"
    ]

    updates = {
        field: body[field]
        for field in allowed_fields
        if field in body
    }

    if "name" in updates:
        updates["name"] = str(updates["name"]).strip()
        if not updates["name"]:
            return jsonify({"error": "Patient name is required."}), 400

    if "phone" in updates:
        updates["phone"] = str(updates["phone"]).strip()
        if not updates["phone"]:
            return jsonify({"error": "Patient phone is required."}), 400

    if "age" in updates:
        try:
            updates["age"] = int(updates["age"])
            if updates["age"] < 0 or updates["age"] > 120:
                raise ValueError
        except (TypeError, ValueError):
            return jsonify({"error": "Please enter a valid patient age."}), 400

    for field in ("gender", "blood", "diagnosis", "notes"):
        if field in updates:
            updates[field] = str(updates[field]).strip()

    if not updates:
        return jsonify({"error": "No patient details provided."}), 400

    updates["updated_at"] = datetime.now(timezone.utc)

    patient = db.patients.find_one_and_update(
        {
            "_id": ObjectId(patient_id),
            "doctor_id": request.doctor["_id"],
        },
        {"$set": updates},
        return_document=True,
    )

    if not patient:
        return jsonify({"error": "Patient not found."}), 404

    return jsonify(serialize_patient(patient)), 200


@patients_bp.delete("/patients/<patient_id>")
@require_auth
def delete_patient(patient_id):
    if not valid_patient_id(patient_id):
        return jsonify({"error": "Invalid patient ID."}), 400

    result = get_db().patients.delete_one({
        "_id": ObjectId(patient_id),
        "doctor_id": request.doctor["_id"],
    })

    if result.deleted_count == 0:
        return jsonify({"error": "Patient not found."}), 404

    return jsonify({"ok": True}), 200
