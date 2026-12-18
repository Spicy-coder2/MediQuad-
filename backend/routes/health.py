from flask import Blueprint, current_app, jsonify

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health():
    """Basic process health check; does not expose database credentials."""
    return jsonify({"status": "ok", "service": "patient-management-api"}), 200


@health_bp.get("/health/database")
def database_health():
    mongo = current_app.extensions["mongo_database"]
    try:
        mongo.ping()
    except Exception:
        current_app.logger.exception("MongoDB health check failed")
        return jsonify({"status": "unavailable", "database": "mongodb"}), 503
    return jsonify({"status": "ok", "database": "mongodb"}), 200
