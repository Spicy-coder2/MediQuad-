"""Explicit database index setup. Run deliberately, not at module import."""
from pymongo import ASCENDING, DESCENDING


def create_indexes(db):
    db.doctors.create_index([("username", ASCENDING)], unique=True)
    db.patients.create_index([("doctor_id", ASCENDING), ("_id", DESCENDING)])
    db.patients.create_index([("doctor_id", ASCENDING), ("name", ASCENDING)])
    db.patients.create_index([("doctor_id", ASCENDING), ("phone", ASCENDING)])
    db.medical_history.create_index([
        ("patient_id", ASCENDING), ("date", DESCENDING)
    ])
    db.sessions.create_index([("token_hash", ASCENDING)], unique=True)
    db.sessions.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)
