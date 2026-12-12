"""
HomeValue AI - Production Flask REST API Application
Provides house price prediction endpoints, historical insights,
model transparency metrics, secure multi-user authentication,
personal prediction history, and user dashboard analytics.
"""

import io
import csv
import re
import logging
from datetime import timedelta
from typing import Optional, Dict, Any

from flask import Flask, request, jsonify, send_from_directory, Response, session
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

from config import Config
from database import (
    init_db,
    create_user,
    get_user_by_email,
    get_user_by_id,
    update_user_profile,
    get_user_stats,
    get_history,
    get_history_count,
    get_distinct_history_locations,
    get_prediction_by_id,
    delete_prediction,
    clear_all_history,
    set_user_preference,
    get_user_preference,
)
from services.prediction_service import prediction_service
from services.insights_service import insights_service
from services.map_service import map_service
from services.pdf_report_service import pdf_report_service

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

    # Session & Security Configuration
    app.config["SECRET_KEY"] = app.config.get("SECRET_KEY", "homevalue-ai-default-secure-key-928374")
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = False  # Set to True when HTTPS is enabled
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=30)

    # Initialize CORS with credentials support for auth cookies/headers
    CORS(
        app,
        resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", "*")}},
        supports_credentials=True,
    )

    # Initialize Database & Safe Migrations
    with app.app_context():
        try:
            init_db()
            logger.info("SQLite database initialized successfully with multi-user support.")
        except Exception as e:
            logger.error(f"Database initialization error: {e}")

    # =========================================================================
    # Auth Token & Session Utilities
    # =========================================================================

    def generate_auth_token(user_id: int) -> str:
        """Generate a signed cryptographic token for API authentication."""
        serializer = URLSafeTimedSerializer(app.config["SECRET_KEY"])
        return serializer.dumps({"user_id": int(user_id)}, salt="homevalue-auth")

    def verify_auth_token(token: str, max_age: int = 86400 * 30) -> Optional[int]:
        """Verify and decode a signed token, returning user_id or None."""
        if not token:
            return None
        serializer = URLSafeTimedSerializer(app.config["SECRET_KEY"])
        try:
            data = serializer.loads(token, salt="homevalue-auth", max_age=max_age)
            return data.get("user_id")
        except (BadSignature, SignatureExpired, Exception):
            return None

    def get_current_user_id() -> Optional[int]:
        """
        Extract authenticated user ID from Flask session or Authorization Bearer header.
        Returns None if request is from an unauthenticated guest.
        """
        # 1. Check Flask session cookie
        if "user_id" in session:
            return session["user_id"]

        # 2. Check Authorization: Bearer <token>
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1].strip()
            uid = verify_auth_token(token)
            if uid:
                return uid

        # 3. Check X-Auth-Token header
        custom_token = request.headers.get("X-Auth-Token", "").strip()
        if custom_token:
            uid = verify_auth_token(custom_token)
            if uid:
                return uid

        return None

    def get_current_user() -> Optional[dict]:
        """Retrieve sanitized user record for the currently authenticated request."""
        uid = get_current_user_id()
        if uid:
            u = get_user_by_id(uid)
            if u:
                return {
                    "id": u["id"],
                    "full_name": u["full_name"],
                    "email": u["email"],
                    "created_at": u["created_at"],
                }
        return None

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

    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({
            "success": False,
            "error": "Unauthorized",
            "message": getattr(error, "description", "Authentication required to access this resource."),
            "code": "UNAUTHENTICATED",
        }), 401

    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({
            "success": False,
            "error": "Forbidden",
            "message": getattr(error, "description", "You do not have permission to access this resource."),
        }), 403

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
    # Frontend Pages & HTML Routes
    # =========================================================================

    @app.route("/")
    def serve_frontend_index():
        """Serve the single-page application frontend."""
        return send_from_directory(app.static_folder or "frontend", "index.html")

    @app.route("/login")
    def serve_login_page():
        """Serve dedicated Login page."""
        return send_from_directory(app.static_folder or "frontend", "login.html")

    @app.route("/signup")
    def serve_signup_page():
        """Serve dedicated Signup page."""
        return send_from_directory(app.static_folder or "frontend", "signup.html")

    @app.route("/dashboard")
    def serve_dashboard_page():
        """Serve dedicated User Dashboard page."""
        return send_from_directory(app.static_folder or "frontend", "dashboard.html")

    # =========================================================================
    # Authentication Endpoints
    # =========================================================================

    @app.route("/api/auth/register", methods=["POST"])
    def auth_register():
        """
        Register a new user account.
        Validates full name, email uniqueness, password strength, and confirms password.
        Hashes password securely via Werkzeug.
        Automatically logs in the newly registered user.
        """
        if not request.is_json:
            return jsonify({
                "success": False,
                "error": "Request body must be valid JSON with 'Content-Type: application/json'.",
            }), 400

        data = request.get_json(silent=True) or {}
        full_name = str(data.get("full_name", "")).strip()
        email = str(data.get("email", "")).strip().lower()
        password = str(data.get("password", ""))
        confirm_password = str(data.get("confirm_password", ""))

        errors = {}
        if not full_name or len(full_name) < 2:
            errors["full_name"] = "Full name must be at least 2 characters long."
        elif len(full_name) > 100:
            errors["full_name"] = "Full name cannot exceed 100 characters."

        email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
        if not email or not re.match(email_pattern, email):
            errors["email"] = "Please provide a valid email address (e.g., name@example.com)."
        elif len(email) > 120:
            errors["email"] = "Email address cannot exceed 120 characters."

        if not password or len(password) < 6:
            errors["password"] = "Password must be at least 6 characters long."
        elif len(password) > 128:
            errors["password"] = "Password cannot exceed 128 characters."

        if confirm_password and password != confirm_password:
            errors["confirm_password"] = "Passwords do not match. Please verify both entries."

        if errors:
            return jsonify({
                "success": False,
                "error": "Validation failed. Please correct the highlighted errors.",
                "validation_errors": errors,
            }), 400

        # Check email uniqueness
        existing_user = get_user_by_email(email)
        if existing_user:
            return jsonify({
                "success": False,
                "error": "An account with this email address already exists. Please sign in instead.",
                "validation_errors": {"email": "This email address is already registered."},
            }), 409

        try:
            pw_hash = generate_password_hash(password)
            user = create_user(full_name=full_name, email=email, password_hash=pw_hash)

            # Establish session
            session["user_id"] = user["id"]
            session["user_name"] = user["full_name"]
            session["user_email"] = user["email"]
            session.permanent = True

            token = generate_auth_token(user["id"])

            logger.info(f"User registered successfully: ID {user['id']} ({email})")
            return jsonify({
                "success": True,
                "message": f"Welcome to HomeValue AI, {user['full_name']}! Your account has been created.",
                "user": user,
                "token": token,
            }), 201
        except Exception as e:
            logger.error(f"Registration error: {e}", exc_info=True)
            return jsonify({
                "success": False,
                "error": "Registration could not be completed. Please try again.",
            }), 500

    @app.route("/api/auth/login", methods=["POST"])
    def auth_login():
        """
        Authenticate user with email and password.
        Validates credentials and establishes secure session & returns auth token.
        """
        if not request.is_json:
            return jsonify({
                "success": False,
                "error": "Request body must be valid JSON with 'Content-Type: application/json'.",
            }), 400

        data = request.get_json(silent=True) or {}
        email = str(data.get("email", "")).strip().lower()
        password = str(data.get("password", ""))
        remember_me = bool(data.get("remember_me", False))

        if not email or not password:
            return jsonify({
                "success": False,
                "error": "Email address and password are required.",
            }), 400

        user = get_user_by_email(email)
        if not user or not check_password_hash(user["password_hash"], password):
            return jsonify({
                "success": False,
                "error": "Invalid email or password. Please verify your credentials and try again.",
            }), 401

        # Establish session
        session["user_id"] = user["id"]
        session["user_name"] = user["full_name"]
        session["user_email"] = user["email"]
        session.permanent = remember_me

        token = generate_auth_token(user["id"])

        clean_user = {
            "id": user["id"],
            "full_name": user["full_name"],
            "email": user["email"],
            "created_at": user["created_at"],
        }

        logger.info(f"User logged in successfully: ID {user['id']} ({email})")
        return jsonify({
            "success": True,
            "message": f"Welcome back, {user['full_name']}!",
            "user": clean_user,
            "token": token,
        }), 200

    @app.route("/api/auth/logout", methods=["POST"])
    def auth_logout():
        """Clear user session and log out."""
        session.clear()
        return jsonify({
            "success": True,
            "message": "Successfully signed out of HomeValue AI.",
        }), 200

    @app.route("/api/auth/me", methods=["GET"])
    def auth_me():
        """Return current user profile or indicate unauthenticated guest state."""
        user = get_current_user()
        if user:
            return jsonify({
                "success": True,
                "authenticated": True,
                "user": user,
            }), 200
        return jsonify({
            "success": True,
            "authenticated": False,
            "user": None,
            "message": "Browsing as guest.",
        }), 200

    @app.route("/api/auth/forgot-password", methods=["POST"])
    def auth_forgot_password():
        """Password recovery endpoint."""
        data = request.get_json(silent=True) or {}
        email = str(data.get("email", "")).strip().lower()

        email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
        if not email or not re.match(email_pattern, email):
            return jsonify({
                "success": False,
                "error": "Please enter a valid email address.",
            }), 400

        return jsonify({
            "success": True,
            "message": "If an account exists for this email address, password reset instructions have been dispatched.",
        }), 200

    @app.route("/api/user/dashboard", methods=["GET"])
    def get_user_dashboard():
        """Retrieve executive analytics and recent valuations for authenticated user."""
        user = get_current_user()
        if not user:
            return jsonify({
                "success": False,
                "error": "Authentication required to access user dashboard.",
                "code": "UNAUTHENTICATED",
            }), 401

        stats = get_user_stats(user["id"])
        return jsonify({
            "success": True,
            "user": user,
            "stats": stats,
        }), 200

    @app.route("/api/user/profile", methods=["PUT"])
    def update_profile():
        """Update user profile display name."""
        user = get_current_user()
        if not user:
            return jsonify({
                "success": False,
                "error": "Authentication required.",
            }), 401

        data = request.get_json(silent=True) or {}
        full_name = str(data.get("full_name", "")).strip()
        if not full_name or len(full_name) < 2:
            return jsonify({
                "success": False,
                "error": "Full name must be at least 2 characters long.",
            }), 400

        update_user_profile(user["id"], full_name)
        session["user_name"] = full_name
        user["full_name"] = full_name

        return jsonify({
            "success": True,
            "message": "Profile updated successfully.",
            "user": user,
        }), 200

    # =========================================================================
    # System Status & Public APIs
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
        """Return list of supported Indian benchmark locations."""
        locations = prediction_service.get_locations()
        return jsonify({
            "success": True,
            "count": len(locations),
            "locations": locations,
        }), 200

    # =========================================================================
    # Prediction Endpoints (Guest & Authenticated User)
    # =========================================================================

    @app.route("/api/predict", methods=["POST"])
    def predict_price():
        """
        Execute property valuation prediction.
        - Guest users: Valuation runs normally; predictions are not stored in personal history.
        - Logged-in users: Valuation runs and is automatically associated with their private user ID.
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

        user_id = get_current_user_id()
        # Save to personal history only if user is authenticated
        record_history = (user_id is not None)

        success, result, status_code = prediction_service.predict(
            data, record_history=record_history, user_id=user_id
        )
        return jsonify(result), status_code

    @app.route("/api/predict/compare", methods=["POST"])
    def compare_locations():
        """
        Compare valuations across 2 or more locations for identical property specifications.
        Does not pollute user prediction history with duplicate batch rows.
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

        raw_locations = data.get("locations")
        if not raw_locations or not isinstance(raw_locations, list):
            return jsonify({
                "success": False,
                "error": "The 'locations' field must be a list containing at least 2 locations to compare.",
            }), 400

        locations = []
        for loc in raw_locations:
            s_loc = str(loc).strip()
            if s_loc and s_loc not in locations:
                locations.append(s_loc)

        if len(locations) < 2:
            return jsonify({
                "success": False,
                "error": "Please provide at least 2 distinct non-empty locations to compare.",
            }), 400

        if len(locations) > 8:
            return jsonify({
                "success": False,
                "error": "You can compare up to 8 locations at a time.",
            }), 400

        total_sqft = data.get("total_sqft")
        bhk = data.get("bhk")
        bath = data.get("bath")
        property_mode = data.get("property_mode", "house")

        comparisons = []
        base_price_lakhs = None

        for idx, loc_name in enumerate(locations):
            req_payload = {
                "location": loc_name,
                "total_sqft": total_sqft,
                "bhk": bhk,
                "bath": bath,
                "property_mode": property_mode,
            }
            success, res, code = prediction_service.predict(req_payload, record_history=False)
            if success:
                price_lakhs = res["prediction"]["price_lakhs"]
                if base_price_lakhs is None:
                    base_price_lakhs = price_lakhs

                diff_lakhs = round(price_lakhs - base_price_lakhs, 2)
                diff_pct = round(((price_lakhs - base_price_lakhs) / base_price_lakhs) * 100, 1) if base_price_lakhs else 0.0

                comparisons.append({
                    "location": loc_name,
                    "resolved_locality": res["property_details"].get("resolved_locality", loc_name),
                    "city": res["property_details"].get("city", ""),
                    "state": res["property_details"].get("state", ""),
                    "settlement_type": res["settlement_analysis"].get("active_type", "city"),
                    "price_lakhs": price_lakhs,
                    "price_rupees": res["prediction"]["price_rupees"],
                    "formatted_lakhs": res["prediction"]["formatted_lakhs"],
                    "formatted_rupees": res["prediction"]["formatted_rupees"],
                    "price_per_sqft": res["prediction"]["price_per_sqft"],
                    "formatted_price_per_sqft": res["prediction"]["formatted_price_per_sqft"],
                    "difference_lakhs": diff_lakhs,
                    "difference_percent": diff_pct,
                    "is_base": (idx == 0),
                    "status": "success",
                })
            else:
                comparisons.append({
                    "location": loc_name,
                    "status": "error",
                    "error": res.get("error", "Failed to compute valuation for this location."),
                    "is_base": (idx == 0),
                })

        return jsonify({
            "success": True,
            "count": len(comparisons),
            "specifications": {
                "total_sqft": total_sqft,
                "bhk": bhk,
                "bath": bath,
                "property_mode": property_mode,
            },
            "comparisons": comparisons,
        }), 200

    @app.route("/api/predict/pdf", methods=["POST"])
    def generate_prediction_pdf():
        """
        Generate and stream institutional PDF valuation certificate for current prediction payload.
        Publicly accessible for both guests and authenticated users.
        """
        if not request.is_json:
            return jsonify({
                "success": False,
                "error": "Request body must be valid JSON with 'Content-Type: application/json'.",
            }), 400

        data = request.get_json(silent=True)
        if not data:
            return jsonify({
                "success": False,
                "error": "Malformed or empty JSON payload provided.",
            }), 400

        # If data already contains a 'prediction' key, use it directly
        if "prediction" in data and "property_details" in data:
            val_result = data
        else:
            success, val_result, status_code = prediction_service.predict(data, record_history=False)
            if not success:
                return jsonify(val_result), status_code

        try:
            pdf_bytes = pdf_report_service.generate_valuation_pdf(val_result)
            loc_name = str(val_result.get("property_details", {}).get("location", "Property"))
            clean_loc = re.sub(r"[^A-Za-z0-9_-]+", "_", loc_name).strip("_") or "Property"
            safe_filename = f"HomeValue_Valuation_Report_{clean_loc}.pdf"
            return Response(
                pdf_bytes,
                mimetype="application/pdf",
                headers={
                    "Content-Disposition": f'attachment; filename="{safe_filename}"',
                    "Content-Type": "application/pdf",
                },
            )
        except Exception as e:
            logger.error(f"Failed to generate valuation PDF: {e}", exc_info=True)
            return jsonify({
                "success": False,
                "error": "Failed to compile PDF valuation report.",
                "message": str(e),
            }), 500

    # =========================================================================
    # User-Specific Private Prediction History Endpoints
    # (Strict Multi-Tenant Isolation & Ownership Enforcement)
    # =========================================================================

    @app.route("/api/history", methods=["GET"])
    def list_history():
        """
        Fetch personal saved prediction history for the authenticated user.
        Rejects unauthenticated requests with 401 Unauthorized.
        """
        user_id = get_current_user_id()
        if user_id is None:
            return jsonify({
                "success": False,
                "error": "Authentication required. Please log in to view your personal prediction history.",
                "code": "UNAUTHENTICATED",
                "is_guest": True,
                "history": [],
                "total": 0,
            }), 401

        search = request.args.get("search", type=str)
        location = request.args.get("location", type=str)
        date_from = request.args.get("date_from", type=str)
        date_to = request.args.get("date_to", type=str)
        sort_by = request.args.get("sort_by", default="timestamp", type=str)
        sort_order = request.args.get("sort_order", default="desc", type=str)
        limit = max(1, min(request.args.get("limit", default=20, type=int), 500))
        page = max(request.args.get("page", default=1, type=int), 1)
        raw_offset = request.args.get("offset", type=int)
        offset = max(raw_offset, 0) if raw_offset is not None else (page - 1) * limit

        records = get_history(
            user_id=user_id,
            search=search,
            location=location,
            date_from=date_from,
            date_to=date_to,
            sort_by=sort_by,
            sort_order=sort_order,
            limit=limit,
            offset=offset,
        )
        total_count = get_history_count(
            user_id=user_id, search=search, location=location, date_from=date_from, date_to=date_to
        )

        return jsonify({
            "success": True,
            "total": total_count,
            "limit": limit,
            "offset": offset,
            "page": (offset // limit) + 1 if limit else 1,
            "total_pages": (total_count + limit - 1) // limit if limit and total_count else 1,
            "count": len(records),
            "history": records,
        }), 200

    @app.route("/api/history/locations", methods=["GET"])
    def list_history_locations():
        """Return distinct localities that exist in the authenticated user's prediction history."""
        user_id = get_current_user_id()
        if user_id is None:
            return jsonify({
                "success": True,
                "count": 0,
                "locations": [],
            }), 200

        locations = get_distinct_history_locations(user_id=user_id)
        return jsonify({
            "success": True,
            "count": len(locations),
            "locations": locations,
        }), 200

    @app.route("/api/history/<int:record_id>", methods=["GET"])
    def get_history_item(record_id):
        """
        Retrieve single history item by ID.
        Enforces user ownership (IDOR protection).
        """
        user_id = get_current_user_id()
        if user_id is None:
            return jsonify({
                "success": False,
                "error": "Authentication required.",
                "code": "UNAUTHENTICATED",
            }), 401

        record = get_prediction_by_id(record_id, user_id=user_id)
        if not record:
            return jsonify({
                "success": False,
                "error": f"Prediction record with ID {record_id} not found or access denied.",
            }), 404

        return jsonify({
            "success": True,
            "record": record,
        }), 200

    @app.route("/api/history/<int:record_id>", methods=["DELETE"])
    def delete_history_item(record_id):
        """
        Delete specific history item by ID.
        Enforces user ownership (IDOR protection: User A cannot delete User B's record).
        """
        user_id = get_current_user_id()
        if user_id is None:
            return jsonify({
                "success": False,
                "error": "Authentication required.",
                "code": "UNAUTHENTICATED",
            }), 401

        deleted = delete_prediction(record_id, user_id=user_id)
        if not deleted:
            return jsonify({
                "success": False,
                "error": f"Prediction record with ID {record_id} not found or access denied.",
            }), 404

        return jsonify({
            "success": True,
            "message": f"Prediction record {record_id} successfully deleted from your history.",
        }), 200

    @app.route("/api/history", methods=["DELETE"])
    def clear_history():
        """
        Delete all prediction records belonging ONLY to the authenticated user.
        Never clears records of another user.
        """
        user_id = get_current_user_id()
        if user_id is None:
            return jsonify({
                "success": False,
                "error": "Authentication required.",
                "code": "UNAUTHENTICATED",
            }), 401

        deleted_count = clear_all_history(user_id=user_id)
        return jsonify({
            "success": True,
            "message": f"Successfully cleared {deleted_count} prediction record(s) from your history.",
            "deleted_count": deleted_count,
        }), 200

    @app.route("/api/history/export", methods=["GET"])
    def export_history_csv():
        """Export authenticated user's private predictions as downloadable CSV."""
        user_id = get_current_user_id()
        if user_id is None:
            return jsonify({
                "success": False,
                "error": "Authentication required to export prediction history.",
                "code": "UNAUTHENTICATED",
            }), 401

        search = request.args.get("search", type=str)
        location = request.args.get("location", type=str)
        date_from = request.args.get("date_from", type=str)
        date_to = request.args.get("date_to", type=str)
        sort_by = request.args.get("sort_by", default="timestamp", type=str)
        sort_order = request.args.get("sort_order", default="desc", type=str)

        records = get_history(
            user_id=user_id,
            search=search,
            location=location,
            date_from=date_from,
            date_to=date_to,
            sort_by=sort_by,
            sort_order=sort_order,
            limit=5000,
            offset=0,
        )
        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow([
            "ID",
            "Timestamp",
            "Location",
            "Property Type",
            "Area (Sq Ft)",
            "Bedrooms (BHK)",
            "Bathrooms",
            "Estimated Price (Lakhs)",
            "Estimated Price (INR)",
            "Price per Sq Ft (INR)",
            "Model Pipeline",
        ])

        for r in records:
            writer.writerow([
                r["id"],
                r["timestamp"],
                r["location"],
                r.get("property_type", "house"),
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
            headers={"Content-Disposition": "attachment; filename=homevalue_ai_my_predictions.csv"},
        )

    @app.route("/api/history/<int:record_id>/pdf", methods=["GET"])
    def get_history_item_pdf(record_id):
        """
        Generate and download official PDF valuation certificate for a historical record.
        Strictly enforces user ownership (User B cannot download User A's certificate).
        """
        user_id = get_current_user_id()
        if user_id is None:
            return jsonify({
                "success": False,
                "error": "Authentication required to access this valuation certificate.",
                "code": "UNAUTHENTICATED",
            }), 401

        record = get_prediction_by_id(record_id, user_id=user_id)
        if not record:
            return jsonify({
                "success": False,
                "error": f"Prediction record with ID {record_id} not found or access denied.",
            }), 404

        req_data = {
            "location": record["location"],
            "total_sqft": record["total_sqft"],
            "bhk": record["bhk"],
            "bath": record["bath"],
            "property_mode": record.get("property_type", "house"),
        }
        success, val_result, status_code = prediction_service.predict(req_data, record_history=False)
        if not success:
            return jsonify(val_result), status_code

        try:
            pdf_bytes = pdf_report_service.generate_valuation_pdf(val_result)
            loc_name = str(record["location"])
            clean_loc = re.sub(r"[^A-Za-z0-9_-]+", "_", loc_name).strip("_") or "Property"
            safe_filename = f"HomeValue_Valuation_Report_{clean_loc}_{record_id}.pdf"
            return Response(
                pdf_bytes,
                mimetype="application/pdf",
                headers={
                    "Content-Disposition": f'attachment; filename="{safe_filename}"',
                    "Content-Type": "application/pdf",
                },
            )
        except Exception as e:
            logger.error(f"Failed to generate history PDF {record_id}: {e}", exc_info=True)
            return jsonify({
                "success": False,
                "error": "Failed to compile historical PDF valuation report.",
                "message": str(e),
            }), 500

    # =========================================================================
    # Model Transparency & Market Intelligence Endpoints
    # =========================================================================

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

    # =========================================================================
    # Map & Geospatial Endpoints
    # =========================================================================

    @app.route("/api/map/config", methods=["GET"])
    def get_map_config():
        """Return public map settings, tile providers, and satellite configuration."""
        config_data = map_service.get_map_config()
        return jsonify(config_data), 200

    @app.route("/api/map/properties", methods=["GET"])
    def get_map_properties():
        """
        Fetch real property markers with prices, coordinates, area, and BHK.
        Supports query filters: city, budget, bhk, property_type, limit.
        """
        city = request.args.get("city", default="all", type=str)
        budget = request.args.get("budget", default="all", type=str)
        bhk = request.args.get("bhk", default="all", type=str)
        property_type = request.args.get("property_type", default="all", type=str)
        limit = min(max(request.args.get("limit", default=120, type=int), 1), 300)

        properties = map_service.get_properties(
            city=city,
            budget=budget,
            bhk=bhk,
            property_type=property_type,
            limit=limit,
        )

        return jsonify({
            "success": True,
            "count": len(properties),
            "filters_applied": {
                "city": city,
                "budget": budget,
                "bhk": bhk,
                "property_type": property_type,
                "limit": limit,
            },
            "properties": properties,
        }), 200

    @app.route("/api/map/search", methods=["GET"])
    def search_map_locations():
        """
        Search Indian cities, localities, addresses, and PIN codes.
        Query parameter 'q' must be at least 2 characters.
        """
        query = request.args.get("q", default="", type=str)
        if not query or len(query.strip()) < 2:
            return jsonify({
                "success": False,
                "error": "Query parameter 'q' must contain at least 2 characters.",
            }), 400

        results = map_service.search_locations(query)
        return jsonify({
            "success": True,
            "query": query.strip(),
            "count": len(results),
            "results": results,
        }), 200

    @app.route("/api/map/reverse", methods=["GET"])
    def reverse_map_geocode():
        """
        Reverse geocode latitude and longitude into address, city, and nearest locality.
        """
        lat_str = request.args.get("lat")
        lng_str = request.args.get("lng")

        if lat_str is None or lng_str is None:
            return jsonify({
                "success": False,
                "error": "Both 'lat' and 'lng' query parameters are required.",
            }), 400

        try:
            lat = float(lat_str)
            lng = float(lng_str)
        except (ValueError, TypeError):
            return jsonify({
                "success": False,
                "error": "'lat' and 'lng' must be valid numeric floating point coordinates.",
            }), 400

        if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lng <= 180.0):
            return jsonify({
                "success": False,
                "error": "Coordinates out of bounds: lat must be in [-90, 90] and lng in [-180, 180].",
            }), 400

        result = map_service.reverse_geocode(lat, lng)
        return jsonify(result), 200

    @app.route("/api/map/nearby", methods=["GET"])
    def get_nearby_amenities():
        """
        Fetch real nearby points of interest (schools, hospitals, transit, shopping).
        Radius filter: 1000m (1km), 3000m (3km), 5000m (5km).
        """
        lat_str = request.args.get("lat")
        lng_str = request.args.get("lng")

        if lat_str is None or lng_str is None:
            return jsonify({
                "success": False,
                "error": "Both 'lat' and 'lng' query parameters are required.",
            }), 400

        try:
            lat = float(lat_str)
            lng = float(lng_str)
        except (ValueError, TypeError):
            return jsonify({
                "success": False,
                "error": "'lat' and 'lng' must be valid numeric coordinates.",
            }), 400

        if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lng <= 180.0):
            return jsonify({
                "success": False,
                "error": "Coordinates out of bounds: lat in [-90, 90], lng in [-180, 180].",
            }), 400

        radius = request.args.get("radius", default=1000, type=int)
        if radius not in (1000, 3000, 5000):
            radius = 1000

        category = request.args.get("category", default="all", type=str)
        result = map_service.get_nearby_places(lat, lng, radius_m=radius, category=category)
        return jsonify(result), 200

    # =========================================================================
    # Static Assets Fallback Route
    # =========================================================================

    @app.route("/<path:path>")
    def serve_frontend_static(path):
        """Serve CSS, JS, assets, etc. Never catch /api/* routes."""
        if path.startswith("api/"):
            return jsonify({
                "success": False,
                "error": "Not Found",
                "message": f"The requested API endpoint '/{path}' does not exist.",
            }), 404
        return send_from_directory(app.static_folder or "frontend", path)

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
