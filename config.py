"""
Configuration module for HomeValue AI backend.
Reads settings from environment variables with sensible production-ready defaults.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env if present
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"

class Config:
    """Base application configuration."""
    ENV = os.getenv("FLASK_ENV", "production")
    DEBUG = os.getenv("FLASK_DEBUG", "0").lower() in ("1", "true", "yes")
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", 5000))
    SECRET_KEY = os.getenv("SECRET_KEY", "homevalue-ai-default-secure-key-928374")

    # Database
    DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "predictions.db"))

    # CORS
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")

    # Artifact paths
    MODEL_PATH = MODELS_DIR / "house_price_pipeline.joblib"
    METRICS_PATH = MODELS_DIR / "metrics.json"
    LOCATIONS_PATH = MODELS_DIR / "locations.json"
    INSIGHTS_PATH = DATA_DIR / "insights_cache.json"
    DATASET_PATH = DATA_DIR / "Bengaluru_House_Data.csv"

    # Validation thresholds
    MIN_SQFT = 150.0
    MAX_SQFT = 50000.0
    MIN_BHK = 1
    MAX_BHK = 16
    MIN_BATH = 1
    MAX_BATH = 16
