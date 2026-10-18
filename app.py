"""
HomeValue AI - Production Flask REST API Application
Provides house price prediction endpoints, historical insights,
model transparency metrics, and SQLite-backed prediction history.
"""

import io
import csv
import logging
from flask import Flask, request, jsonify, send_from_directory, Response
from flask_cors import CORS

from config import Config
from database import (
    init_db,
    get_history,
    get_history_count,
    get_prediction_by_id,
    delete_prediction,
    clear_all_history,
    set_user_preference,
    get_user_preference,
)
from services.prediction_service import prediction_service
from services.insights_service import insights_service

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("homevalue-ai")


def create_app(config_class=Config):
    """Application factory for HomeValue AI."""
    app = Flask(
        __name__,
        static_folder="frontend",
        static_url_path="",
    )
    app.config.from_object(config_class)

    # Initialize CORS
    CORS(app, resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", "*")}})

    # Initialize Database
    with app.app_context():
        try:
            init_db()
            logger.info("SQLite database initialized successfully.")
        except Exception as e:
            logger.error(f"Database initialization error: {e}")

    # =========================================================================
    # Error Handlers
    # =========================================================================

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({
            "success": False,
            "error": "Bad Request",
            "message": getattr(error, "description", "Malformed request syntax or invalid parameters."),
        }), 400

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            "success": False,
            "error": "Not Found",
            "message": "The requested API endpoint does not exist.",
        }), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({
            "success": False,
            "error": "Method Not Allowed",
            "message": "The HTTP method is not allowed for this resource.",
        }), 405

    @app.errorhandler(500)
    def internal_server_error(error):
        logger.error(f"Internal server error: {error}")
        return jsonify({
            "success": False,
            "error": "Internal Server Error",
            "message": "An unexpected server error occurred. Please try again later.",
        }), 500

    # =========================================================================
    # Frontend Routes
    # =========================================================================

    @app.route("/")
    def serve_frontend_index():
        """Serve the single-page application frontend."""
        return send_from_directory(app.static_folder, "index.html")

    @app.route("/<path:path>")
    def serve_frontend_static(path):
        """Serve CSS, JS, assets, etc."""
        return send_from_directory(app.static_folder, path)

    # =========================================================================
    # API Endpoints
    # =========================================================================

    @app.route("/api/health", methods=["GET"])
    def health_check():
        """Check API operational status and whether ML pipeline is loaded."""
        is_loaded = prediction_service.is_loaded
        return jsonify({
            "status": "healthy" if is_loaded else "degraded",
            "model_loaded": is_loaded,
            "model_name": prediction_service.metrics.get("model_name", "Ridge Regression"),
            "supported_locations_count": len(prediction_service.locations),
            "environment": app.config.get("ENV", "production"),
        }), 200

    @app.route("/api/locations", methods=["GET"])
    def get_locations():
        """Return list of supported Bengaluru locations from dataset."""
        locations = prediction_service.get_locations()
        return jsonify({
            "success": True,
            "count": len(locations),
            "locations": locations,
        }), 200

    @app.route("/api/predict", methods=["POST"])
    def predict_price():
        """
        Predict Bengaluru house price from location, total_sqft, bhk, and bath.
        Validates payload, executes model inference, records prediction into history,
        and returns formatted currency outputs.
        """
        if not request.is_json:
            return jsonify({
                "success": False,
                "error": "Request body must be valid JSON with 'Content-Type: application/json'.",
            }), 400

        data = request.get_json(silent=True)
        if data is None:
            return jsonify({
                "success": False,
                "error": "Malformed or empty JSON payload provided.",
            }), 400

        success, result, status_code = prediction_service.predict(data, record_history=True)
        return jsonify(result), status_code

    @app.route("/api/metrics", methods=["GET"])
    def get_model_metrics():
        """Return genuine evaluation metrics and transparency information for the trained model."""
        metrics = prediction_service.get_metrics()
        if not metrics:
            return jsonify({
                "success": False,
                "error": "Model metrics not available. Ensure training pipeline was run.",
            }), 404

        return jsonify({
            "success": True,
            "metrics": metrics,
        }), 200

    @app.route("/api/insights", methods=["GET"])
    def get_market_insights():
        """Return aggregated statistical insights for Bengaluru real-estate market."""
        data = insights_service.get_insights()
        return jsonify({
            "success": True,
            "insights": data,
        }), 200

    @app.route("/api/history", methods=["GET"])
    def list_history():
        """Fetch saved prediction history with optional search and pagination."""
        search = request.args.get("search", type=str)
        limit = min(request.args.get("limit", default=100, type=int), 500)
        offset = max(request.args.get("offset", default=0, type=int), 0)

        records = get_history(search=search, limit=limit, offset=offset)
        total_count = get_history_count(search=search)

        return jsonify({
            "success": True,
            "total": total_count,
            "limit": limit,
            "offset": offset,
            "count": len(records),
            "history": records,
        }), 200

    @app.route("/api/history/<int:record_id>", methods=["GET"])
    def get_history_item(record_id):
        """Retrieve single history item by ID."""
        record = get_prediction_by_id(record_id)
        if not record:
            return jsonify({
                "success": False,
                "error": f"Prediction record with ID {record_id} not found.",
            }), 404
        return jsonify({
            "success": True,
            "record": record,
        }), 200

    @app.route("/api/history/<int:record_id>", methods=["DELETE"])
    def delete_history_item(record_id):
        """Delete specific history item by ID."""
        deleted = delete_prediction(record_id)
        if not deleted:
            return jsonify({
                "success": False,
                "error": f"Prediction record with ID {record_id} not found.",
            }), 404
        return jsonify({
            "success": True,
            "message": f"Prediction record {record_id} successfully deleted.",
        }), 200

    @app.route("/api/history", methods=["DELETE"])
    def clear_history():
        """Delete all prediction records."""
        deleted_count = clear_all_history()
        return jsonify({
            "success": True,
            "message": f"Successfully cleared {deleted_count} prediction record(s).",
            "deleted_count": deleted_count,
        }), 200

    @app.route("/api/history/export", methods=["GET"])
    def export_history_csv():
        """Export all historical predictions as downloadable CSV."""
        records = get_history(limit=5000, offset=0)
        output = io.StringIO()
        writer = csv.writer(output)

        # Header
        writer.writerow([
            "ID",
            "Timestamp",
            "Location",
            "Area (Sq Ft)",
            "Bedrooms (BHK)",
            "Bathrooms",
            "Estimated Price (Lakhs)",
            "Estimated Price (INR)",
            "Price per Sq Ft (INR)",
            "Model Used",
        ])

        for r in records:
            writer.writerow([
                r["id"],
                r["timestamp"],
                r["location"],
                r["total_sqft"],
                r["bhk"],
                r["bath"],
                r["predicted_price_lakhs"],
                r["predicted_price_rupees"],
                r["price_per_sqft"],
                r["model_name"],
            ])

        csv_content = output.getvalue()
        return Response(
            csv_content,
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=homevalue_ai_predictions.csv"},
        )

    @app.route("/api/preferences", methods=["GET", "POST"])
    def user_preferences():
        """Read or update user preferences (e.g. theme)."""
        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            key = data.get("key")
            value = data.get("value")
            if not key or value is None:
                return jsonify({"success": False, "error": "Both 'key' and 'value' are required."}), 400
            set_user_preference(str(key), str(value))
            return jsonify({"success": True, "message": f"Preference '{key}' saved."}), 200
        else:
            key = request.args.get("key")
            if not key:
                return jsonify({"success": False, "error": "Query parameter 'key' is required."}), 400
            val = get_user_preference(key)
            return jsonify({"success": True, "key": key, "value": val}), 200

    return app


app = create_app()

if __name__ == "__main__":
    port = Config.PORT
    host = Config.HOST
    print("=" * 60)
    print(f" Starting HomeValue AI Server on http://{host}:{port}")
    print(" Production-style WSGI readiness active.")
    print("=" * 60)
    app.run(host=host, port=port, debug=Config.DEBUG)
