"""Application package for the modular Flask backend."""
from flask import Flask, jsonify
from backend.config.settings import Config
from backend.database.connection import MongoDatabase
from backend.routes.pages import pages_bp
from backend.routes.health import health_bp
from backend.routes.auth import auth_bp
from backend.routes.patients import patients_bp
from backend.routes.records import records_bp

def create_app(config_object=Config):
    """Create and configure the Flask application."""
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )
    app.config.from_object(config_object)

    # Keep one MongoDB client per Flask application instance.
    mongo = MongoDatabase(app.config["MONGO_URI"], app.config["MONGO_DB_NAME"])
    mongo.init_app(app)
    app.extensions["mongo_database"] = mongo
    app.register_blueprint(pages_bp)
    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(auth_bp, url_prefix="/api")
    app.register_blueprint(patients_bp, url_prefix="/api")
    app.register_blueprint(records_bp, url_prefix="/api")

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(500)
    def internal_error(_error):
        app.logger.exception("Unhandled application error")
        return jsonify({"error": "Internal server error"}), 500

    return app
