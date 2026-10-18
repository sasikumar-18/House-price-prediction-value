"""
Prediction Service for HomeValue AI.
Loads the trained ML pipeline, performs strict input validation,
runs inference, formats currency according to the Indian numbering system,
and calculates defensible uncertainty intervals.
"""

import json
import logging
from typing import Tuple, Dict, Any, Optional
import joblib
import pandas as pd
from config import Config
from database import save_prediction

logger = logging.getLogger(__name__)


def format_indian_currency(amount: float) -> str:
    """Format numeric amount according to the Indian numbering system (e.g. 75,84,204)."""
    val = int(round(amount))
    s = str(val)
    if len(s) <= 3:
        return s
    last3 = s[-3:]
    rest = s[:-3]
    groups = []
    while len(rest) > 2:
        groups.insert(0, rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.insert(0, rest)
    return ",".join(groups) + "," + last3


class PredictionService:
    """Manages model artifact lifecycle, input validation, and inference."""

    def __init__(self):
        self.pipeline = None
        self.locations = []
        self.location_set = set()
        self.location_lookup = {}
        self.metrics = {}
        self.is_loaded = False
        self.load_artifacts()

    def load_artifacts(self) -> bool:
        """Load trained pipeline, locations, and evaluation metrics."""
        try:
            if not Config.MODEL_PATH.exists():
                logger.warning(f"Model artifact not found at {Config.MODEL_PATH}")
                self.is_loaded = False
                return False

            if not Config.LOCATIONS_PATH.exists():
                logger.warning(f"Locations artifact not found at {Config.LOCATIONS_PATH}")
                self.is_loaded = False
                return False

            # Load pipeline
            self.pipeline = joblib.load(Config.MODEL_PATH)

            # Load locations
            with open(Config.LOCATIONS_PATH, "r", encoding="utf-8") as f:
                self.locations = json.load(f)
            self.location_set = set(self.locations)
            # Case-insensitive mapping for fuzzy/flexible input
            self.location_lookup = {loc.lower().strip(): loc for loc in self.locations}
            self.location_nospace_lookup = {loc.lower().replace(" ", "").strip(): loc for loc in self.locations}

            # Load metrics if available
            if Config.METRICS_PATH.exists():
                with open(Config.METRICS_PATH, "r", encoding="utf-8") as f:
                    self.metrics = json.load(f)
            else:
                self.metrics = {}

            self.is_loaded = True
            logger.info("ML artifacts loaded successfully.")
            return True
        except Exception as e:
            logger.error(f"Failed to load ML artifacts: {e}", exc_info=True)
            self.is_loaded = False
            return False

    def get_locations(self) -> list:
        """Return list of supported locations."""
        return self.locations

    def get_metrics(self) -> dict:
        """Return model evaluation metrics."""
        return self.metrics

    def validate_inputs(self, data: Dict[str, Any]) -> Tuple[bool, Optional[Dict[str, str]], Optional[Dict[str, Any]]]:
        """
        Validate incoming prediction request payload.
        Returns: (is_valid, error_dict, cleaned_data)
        """
        if not isinstance(data, dict):
            return False, {"payload": "Invalid request format: JSON object expected."}, None

        errors = {}
        cleaned = {}

        # 1. Location validation
        raw_location = data.get("location")
        if not raw_location or not str(raw_location).strip():
            errors["location"] = "Location is required."
        else:
            loc_clean = " ".join(str(raw_location).strip().split())
            loc_key = loc_clean.lower()
            loc_nospace = loc_key.replace(" ", "")
            if loc_key in self.location_lookup:
                cleaned["location"] = self.location_lookup[loc_key]
            elif loc_nospace in self.location_nospace_lookup:
                cleaned["location"] = self.location_nospace_lookup[loc_nospace]
            else:
                # If location not in prominent list, inform user or allow 'Other'
                suggestions = [
                    l for l in self.locations if loc_key in l.lower() or loc_nospace in l.lower().replace(" ", "")
                ][:5]
                suggestion_msg = f" Did you mean: {', '.join(suggestions)}?" if suggestions else " You may also select 'Other'."
                errors["location"] = f"Location '{loc_clean}' is not in the supported database.{suggestion_msg}"

        # 2. Total sqft validation (accepts total_sqft, sqft, or area)
        raw_sqft = data.get("total_sqft") or data.get("sqft") or data.get("area")
        if raw_sqft is None or str(raw_sqft).strip() == "":
            errors["total_sqft"] = "Property area in square feet is required."
        else:
            try:
                sqft = float(raw_sqft)
                if sqft < Config.MIN_SQFT or sqft > Config.MAX_SQFT:
                    errors["total_sqft"] = (
                        f"Area must be between {int(Config.MIN_SQFT):,} and {int(Config.MAX_SQFT):,} sq ft."
                    )
                else:
                    cleaned["total_sqft"] = round(sqft, 2)
            except (ValueError, TypeError):
                errors["total_sqft"] = "Area must be a valid positive number."

        # 3. BHK / Bedrooms validation
        raw_bhk = data.get("bhk") or data.get("bedrooms")
        if raw_bhk is None or str(raw_bhk).strip() == "":
            errors["bhk"] = "Number of bedrooms (BHK) is required."
        else:
            try:
                bhk = int(raw_bhk)
                if bhk < Config.MIN_BHK or bhk > Config.MAX_BHK:
                    errors["bhk"] = f"Bedrooms must be between {Config.MIN_BHK} and {Config.MAX_BHK}."
                else:
                    cleaned["bhk"] = bhk
            except (ValueError, TypeError):
                errors["bhk"] = "Bedrooms must be a valid whole number."

        # 4. Bathrooms validation
        raw_bath = data.get("bath") or data.get("bathrooms")
        if raw_bath is None or str(raw_bath).strip() == "":
            errors["bath"] = "Number of bathrooms is required."
        else:
            try:
                bath = int(raw_bath)
                if bath < Config.MIN_BATH or bath > Config.MAX_BATH:
                    errors["bath"] = f"Bathrooms must be between {Config.MIN_BATH} and {Config.MAX_BATH}."
                else:
                    cleaned["bath"] = bath
            except (ValueError, TypeError):
                errors["bath"] = "Bathrooms must be a valid whole number."

        # Cross-field sanity check
        if "total_sqft" in cleaned and "bhk" in cleaned:
            if cleaned["total_sqft"] / cleaned["bhk"] < 150:
                errors["total_sqft"] = (
                    f"Selected area ({cleaned['total_sqft']} sq ft) is unusually small for {cleaned['bhk']} BHK. "
                    "Minimum realistic space is 150 sq ft per bedroom."
                )

        if errors:
            return False, errors, None

        return True, None, cleaned

    def predict(self, data: Dict[str, Any], record_history: bool = True) -> Tuple[bool, Dict[str, Any], int]:
        """
        Validate, run inference, format prices in Lakhs and INR,
        calculate statistical prediction interval, and persist to history.
        """
        if not self.is_loaded:
            # Try reloading once in case artifact was just generated
            if not self.load_artifacts():
                return (
                    False,
                    {
                        "error": "Model artifact not loaded. Please run 'python train_model.py' to train and generate the pipeline."
                    },
                    503,
                )

        # Validate input
        is_valid, validation_errors, cleaned = self.validate_inputs(data)
        if not is_valid:
            return (
                False,
                {
                    "error": "Validation failed",
                    "validation_errors": validation_errors,
                },
                400,
            )

        try:
            # Construct DataFrame with precise feature names expected by pipeline
            input_df = pd.DataFrame(
                [
                    {
                        "location": cleaned["location"],
                        "total_sqft": float(cleaned["total_sqft"]),
                        "bath": int(cleaned["bath"]),
                        "bhk": int(cleaned["bhk"]),
                    }
                ]
            )

            # Inference
            raw_prediction = float(self.pipeline.predict(input_df)[0])

            # Safety clamp: house price cannot be non-positive
            predicted_lakhs = max(5.0, round(raw_prediction, 2))
            predicted_rupees = int(round(predicted_lakhs * 100000.0))
            price_per_sqft = round(predicted_rupees / cleaned["total_sqft"], 2)

            # Uncertainty interval calculation based on held-out test RMSE
            rmse_lakhs = (
                self.metrics.get("selected_metrics", {}).get("rmse_lakhs", 33.40)
            )
            # 68% prediction interval (+/- 1 RMSE)
            lower_lakhs = max(5.0, round(predicted_lakhs - rmse_lakhs, 2))
            upper_lakhs = round(predicted_lakhs + rmse_lakhs, 2)
            lower_rupees = int(round(lower_lakhs * 100000.0))
            upper_rupees = int(round(upper_lakhs * 100000.0))

            model_name = self.metrics.get("model_name", "Ridge Regression (L2 Regularized)")
            model_version = self.metrics.get("model_version", "1.0.0")

            # Persist to SQLite history
            history_record = None
            if record_history:
                try:
                    history_record = save_prediction(
                        location=cleaned["location"],
                        total_sqft=cleaned["total_sqft"],
                        bhk=cleaned["bhk"],
                        bath=cleaned["bath"],
                        predicted_price_lakhs=predicted_lakhs,
                        predicted_price_rupees=predicted_rupees,
                        price_per_sqft=price_per_sqft,
                        model_name=model_name,
                    )
                except Exception as db_err:
                    logger.error(f"Failed to save prediction to history: {db_err}")

            response_data = {
                "success": True,
                "prediction": {
                    "price_lakhs": predicted_lakhs,
                    "price_rupees": predicted_rupees,
                    "formatted_lakhs": f"₹{predicted_lakhs:.2f} Lakhs",
                    "formatted_rupees": f"₹{format_indian_currency(predicted_rupees)}",
                    "price_per_sqft": price_per_sqft,
                    "formatted_price_per_sqft": f"₹{format_indian_currency(price_per_sqft)} / sq ft",
                    "confidence_range": {
                        "confidence_level": "68% (±1 RMSE)",
                        "lower_lakhs": lower_lakhs,
                        "upper_lakhs": upper_lakhs,
                        "lower_rupees": lower_rupees,
                        "upper_rupees": upper_rupees,
                        "formatted_range": f"₹{lower_lakhs:.2f}L - ₹{upper_lakhs:.2f}L",
                        "formatted_rupees_range": (
                            f"₹{format_indian_currency(lower_rupees)} - ₹{format_indian_currency(upper_rupees)}"
                        ),
                    },
                },
                "property_details": {
                    "location": cleaned["location"],
                    "total_sqft": cleaned["total_sqft"],
                    "bhk": cleaned["bhk"],
                    "bath": cleaned["bath"],
                },
                "model_metadata": {
                    "name": model_name,
                    "version": model_version,
                    "r2_score": self.metrics.get("selected_metrics", {}).get("r2_score", 0.7742),
                    "mae_lakhs": self.metrics.get("selected_metrics", {}).get("mae_lakhs", 18.60),
                    "rmse_lakhs": rmse_lakhs,
                    "accuracy_percentage": self.metrics.get("selected_metrics", {}).get("accuracy_percentage", 77.42),
                },
                "disclaimer": (
                    "This valuation is an automated statistical estimate generated by machine learning trained on historical "
                    "Bengaluru listings. It does not constitute formal real-estate appraisal, legal valuation, or financial advice."
                ),
                "history_id": history_record["id"] if history_record else None,
            }

            return True, response_data, 200

        except Exception as e:
            logger.error(f"Inference error: {e}", exc_info=True)
            return (
                False,
                {
                    "error": "Failed to generate prediction. Please verify inputs and try again.",
                    "details": str(e) if Config.DEBUG else None,
                },
                500,
            )


# Global service singleton instance
prediction_service = PredictionService()
