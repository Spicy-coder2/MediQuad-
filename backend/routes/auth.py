"""Authentication routes for doctors."""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import Blueprint, current_app, jsonify, request
from werkzeug.security import check_password_hash

auth_bp = Blueprint("auth", __name__)


def get_db():
    return current_app.extensions["mongo_database"].db


def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def require_auth(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        scheme, _, token = header.partition(" ")

        if scheme.lower() != "bearer" or not token.strip():
            return jsonify({"error": "Authentication required."}), 401

        token = token.strip()
        db = get_db()

        session = db.sessions.find_one({
            "token_hash": hash_token(token)
        })

        if not session:
            return jsonify({"error": "Invalid or expired session."}), 401

        expires_at = session.get("expires_at")
        if not expires_at:
            return jsonify({"error": "Invalid or expired session."}), 401

        # PyMongo commonly returns UTC datetimes without timezone information.
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if expires_at <= datetime.now(timezone.utc):
            db.sessions.delete_one({"_id": session["_id"]})
            return jsonify({"error": "Invalid or expired session."}), 401

        doctor = db.doctors.find_one({"_id": session["doctor_id"]})

        if not doctor:
            return jsonify({"error": "Doctor account not found."}), 401

        request.doctor = doctor
        request.auth_token = token
        request.auth_session = session

        return view(*args, **kwargs)

    return wrapped


@auth_bp.post("/login")
def login():
    body = request.get_json(silent=True) or {}

    username = str(body.get("username", "")).strip()
    password = str(body.get("password", ""))

    if not username or not password:
        return jsonify({"error": "Username and password are required."}), 400

    db = get_db()
    doctor = db.doctors.find_one({"username": username})

    if not doctor or not check_password_hash(
        doctor.get("password_hash", ""),
        password
    ):
        return jsonify({"error": "Incorrect username or password."}), 401

    token = secrets.token_urlsafe(36)
    now = datetime.now(timezone.utc)

    db.sessions.insert_one({
        "token_hash": hash_token(token),
        "doctor_id": doctor["_id"],
        "created_at": now,
        "expires_at": now + timedelta(hours=8),
    })

    return jsonify({
        "token": token,
        "doctor": {
            "name": doctor.get("full_name", ""),
            "specialty": doctor.get("specialty", ""),
            "code": doctor.get("doctor_code", ""),
        },
    }), 200


@auth_bp.post("/logout")
@require_auth
def logout():
    db = get_db()

    db.sessions.delete_one({
        "_id": request.auth_session["_id"]
    })

    return jsonify({"ok": True}), 200


@auth_bp.get("/me")
@require_auth
def me():
    doctor = request.doctor

    return jsonify({
        "name": doctor.get("full_name", ""),
        "specialty": doctor.get("specialty", ""),
        "code": doctor.get("doctor_code", ""),
    }), 200
