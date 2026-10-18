# HomeValue AI — Intelligent House Price Prediction Platform

![License: CC0-1.0](https://img.shields.io/badge/License-CC0_1.0-blue.svg)
![Python: 3.11+](https://img.shields.io/badge/Python-3.11%2B-brightgreen.svg)
![Framework: Flask](https://img.shields.io/badge/Backend-Flask_3.1-black.svg)
![ML: Scikit-Learn](https://img.shields.io/badge/ML-Scikit--Learn_1.9-orange.svg)
![Tests: Pytest](https://img.shields.io/badge/Tests-19%20Passing-success.svg)

> **HomeValue AI** is an end-to-end, production-style portfolio web platform that delivers real-estate house price valuations and market analytics for Bengaluru, Karnataka, India. Powered by a trained regularized machine learning pipeline, Flask REST API, SQLite audit trail, and an interactive modern dark/light dashboard.

---

## Key Highlights & Features

- **Trained Machine Learning Pipeline**: Evaluated Ridge Regression (L2 Regularized) against Random Forest Regression on strictly held-out test data. Ridge achieved **77.42% Test R²**, **MAE of ₹18.60 Lakhs**, and deterministic, sub-15ms inference.
- **Statistically Defensible Uncertainty Intervals**: Computes 68% confidence intervals ($\pm 1 \text{ RMSE}$) derived directly from held-out test evaluation.
- **Indian Numbering & Currency System**: Formats valuations seamlessly in both Lakhs and INR (`₹75,84,204` / `₹75.84 Lakhs`), including price per square foot.
- **Searchable Autocomplete**: Real-time combobox with instant filtering across all 238 dataset-supported localities (plus fallback to 'Other').
- **Market Intelligence Analytics**: 5 interactive Chart.js visualizations covering price distributions, BHK trends, locality listing volume, area-to-price curves, and model benchmarking.
- **Persistent SQLite Audit Log**: Complete history of predictions with search, per-record deletion, modal breakdown, and CSV data export.
- **Accessible Dual-Theme System**: Navy & Electric Blue SaaS aesthetic with one-click Light/Dark theme toggle saved to `localStorage`.
- **Production WSGI Deployment**: Preconfigured for Waitress (Windows/Linux) and Gunicorn (Linux/macOS) with production guards preventing debug mode in production.
- **100% Automated Pytest Suite**: 19 automated tests covering API endpoints, input boundary checks, artifact loading, and model inference.

---

## Architecture Overview

```mermaid
graph TD
    Client["Frontend Browser<br>(HTML5 / CSS3 / ES6+ / Chart.js)"]
    API["Flask REST API Server<br>(app.py / wsgi.py)"]
    Service["Prediction Service<br>(services/prediction_service.py)"]
    Pipeline["Scikit-Learn Pipeline<br>(ColumnTransformer + Ridge L2)"]
    DB[("SQLite Database<br>predictions.db")]
    Data[("Kaggle Bengaluru Dataset<br>data/Bengaluru_House_Data.csv")]

    Client -- "POST /api/predict" --> API
    Client -- "GET /api/insights" --> API
    Client -- "GET /api/history" --> API
    API --> Service
    Service -- "Inference" --> Pipeline
    Service -- "Log Audit" --> DB
    Data -- "train_model.py" --> Pipeline
```

---

## Machine Learning Pipeline & Benchmarking

The model was trained on the **Kaggle Bengaluru House Price Dataset** (CC0 Public Domain).

### Data Preprocessing & Cleaning
1. **Missing Data Handling**: Filtered null entries across core dimensions (`location`, `size`, `total_sqft`, `bath`, `price`).
2. **Range & Unit Parsing**: Converted text ranges (e.g., `2100 - 2850`) to their mathematical midpoint ($2,475 \text{ sq ft}$) and discarded corrupt unparseable units.
3. **BHK Extraction**: Regex extraction of integer bedrooms from descriptive strings (`2 BHK`, `4 Bedroom`).
4. **Domain Outlier Removal**:
   - Minimum habitable space: Removed properties with $\frac{\text{total\_sqft}}{\text{bhk}} < 300$.
   - Bathroom sanity filter: $\text{bath} \le \text{bhk} + 2$.
   - Price per square foot filter: Removed records outside $\pm 1 \text{ standard deviation}$ of location mean.
5. **Locality Consolidation**: Standardized locality names (removing duplicate whitespace); mapped low-frequency localities ($< 10$ listings) into `'Other'`.
6. **Feature Encoding**: `StandardScaler` for continuous features (`total_sqft`, `bath`, `bhk`) and `OneHotEncoder(handle_unknown='ignore')` for `location`. Preprocessing is fit strictly on training splits to prevent data leakage.

### Model Comparison Matrix (Held-out Test Set)

| Model | Hyperparameters | Test $R^2$ Score | MAE (Lakhs) | RMSE (Lakhs) | Decision |
|---|---|---|---|---|---|
| **Ridge Regression (Selected)** | $\alpha = 1.0, \text{random\_state}=42$ | **0.7742 (77.42%)** | **₹18.60L** | **₹33.40L** | **Selected for Production** |
| Random Forest Regressor | $n=100, \text{max\_depth}=15$ | 0.7581 (75.81%) | ₹18.81L | ₹34.57L | Comparison Baseline |

> **Selection Rationale**: Ridge Regression yielded higher generalization accuracy, lower mean error, minimal memory footprint, and sub-millisecond inference latency without risk of tree-overfitting on regional outliers.

---

## Project Structure

```
homevalue-ai/
├── app.py                      # Flask REST application & static routes
├── wsgi.py                     # Production WSGI server (Waitress/Gunicorn)
├── config.py                   # Environment configuration & boundary limits
├── database.py                 # SQLite persistence & history management
├── train_model.py              # ML data cleaning, training & evaluation
├── requirements.txt            # Python dependencies
├── .env.example                # Sample environment variables
├── .gitignore                  # Git exclusion rules
├── README.md                   # Documentation
├── data/
│   ├── README.md               # Dataset source & schema docs
│   ├── Bengaluru_House_Data.csv# Raw Kaggle property dataset
│   └── insights_cache.json     # Precomputed market analytics
├── models/
│   ├── house_price_pipeline.joblib # Saved scikit-learn pipeline
│   ├── metrics.json            # Genuine model evaluation report
│   └── locations.json          # 238 supported localities list
├── services/
│   ├── __init__.py
│   ├── prediction_service.py   # Validation, inference & currency formatting
│   └── insights_service.py     # Aggregated dataset statistics
├── frontend/
│   ├── index.html              # Single page application markup
│   ├── style.css               # Responsive design system & themes
│   ├── script.js               # Reactive UI, autocomplete & Chart.js logic
│   └── assets/
│       └── logo.svg            # Custom SVG vector brand logo
└── tests/
    ├── __init__.py
    ├── test_api.py             # 13 REST API endpoint & route tests
    └── test_model.py           # 6 Machine learning pipeline & unit tests
```

---

## Installation & Local Setup

### 1. Prerequisites
- **Python 3.11+** (Python 3.11, 3.12, or 3.13)
- `git`

### 2. Clone Repository
```bash
git clone https://github.com/your-username/homevalue-ai.git
cd homevalue-ai
```

### 3. Setup Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

### 5. Train & Generate ML Artifacts
```bash
python train_model.py
```
*This downloads the raw dataset (if missing), cleans 13,320 rows down to 10,228 records, trains Ridge and Random Forest models, and exports `house_price_pipeline.joblib`, `metrics.json`, and `locations.json`.*

### 6. Run Test Suite
```bash
python -m pytest -v
```
*Expected: 19 passed tests in ~5 seconds.*

---

## Running the Application

### Development Server
```bash
python app.py
```
Open [http://localhost:5000](http://localhost:5000) in your web browser.

### Production WSGI Server
On Windows / Linux using **Waitress**:
```bash
python wsgi.py
```
Or with custom port and host:
```bash
waitress-serve --host=0.0.0.0 --port=5000 wsgi:app
```

On Linux / macOS using **Gunicorn**:
```bash
gunicorn -w 4 -b 0.0.0.0:5000 wsgi:app
```

---

## REST API Reference

### 1. Health Check
`GET /api/health`
```json
{
  "environment": "production",
  "model_loaded": true,
  "model_name": "Ridge Regression (L2 Regularized)",
  "status": "healthy",
  "supported_locations_count": 238
}
```

### 2. Supported Localities
`GET /api/locations`
```json
{
  "count": 238,
  "locations": ["7th Phase JP Nagar", "Electronic City", "Indira Nagar", "Whitefield", "...", "Other"],
  "success": true
}
```

### 3. Generate Prediction
`POST /api/predict`
**Request Headers**: `Content-Type: application/json`
**Request Body**:
```json
{
  "location": "Whitefield",
  "total_sqft": 1650,
  "bhk": 3,
  "bath": 2
}
```
**Response (200 OK)**:
```json
{
  "success": true,
  "prediction": {
    "price_lakhs": 83.21,
    "price_rupees": 8321000,
    "formatted_lakhs": "₹83.21 Lakhs",
    "formatted_rupees": "₹83,21,000",
    "price_per_sqft": 5043.03,
    "formatted_price_per_sqft": "₹5,043 / sq ft",
    "confidence_range": {
      "confidence_level": "68% (±1 RMSE)",
      "lower_lakhs": 49.81,
      "upper_lakhs": 116.61,
      "formatted_range": "₹49.81L - ₹116.61L",
      "formatted_rupees_range": "₹49,81,000 - ₹1,16,61,000"
    }
  },
  "property_details": {
    "location": "Whitefield",
    "total_sqft": 1650.0,
    "bhk": 3,
    "bath": 2
  },
  "model_metadata": {
    "name": "Ridge Regression (L2 Regularized)",
    "version": "1.0.0",
    "r2_score": 0.7742,
    "mae_lakhs": 18.60,
    "rmse_lakhs": 33.40,
    "accuracy_percentage": 77.42
  },
  "history_id": 1
}
```

### 4. Model Metrics & Transparency
`GET /api/metrics`
Returns complete training parameters, preprocessing steps, dataset split sizes, and comparative evaluation stats.

### 5. Market Insights
`GET /api/insights`
Returns aggregated dataset summaries, price histogram buckets, BHK averages, and top 10 locality volume rankings.

### 6. Prediction History
- `GET /api/history`: List saved predictions (supports `?search=...`, `?limit=...`, `?offset=...`).
- `GET /api/history/<id>`: Retrieve single prediction record by ID.
- `DELETE /api/history/<id>`: Delete single prediction record.
- `DELETE /api/history`: Clear all history records.
- `GET /api/history/export`: Stream history as a downloadable CSV attachment (`homevalue_ai_predictions.csv`).

---

## Deployment Guide

### Option A: Render / Railway / Fly.io (PaaS)
1. Commit code to GitHub repository.
2. Link repository to Render or Railway.
3. Set build command: `pip install -r requirements.txt && python train_model.py`
4. Set start command: `gunicorn -w 2 -b 0.0.0.0:$PORT wsgi:app`
5. Configure environment variables (`FLASK_ENV=production`, `PORT=5000`).

### Option B: AWS EC2 / DigitalOcean Droplet
1. Clone repository to server.
2. Create and activate Python virtual environment.
3. Install dependencies and run `python train_model.py`.
4. Configure systemd service running `gunicorn` or `waitress`.
5. Place Nginx as reverse proxy with SSL via Let's Encrypt.

---

## Dataset Attribution & Disclaimer

- **Dataset**: Kaggle Bengaluru House Price Data (Amit Parnerkar)
- **License**: Creative Commons CC0: Public Domain
- **Disclaimer**: *Valuations generated by HomeValue AI are statistical estimates produced by machine learning trained on historical real-estate sales transactions. They do not constitute certified legal appraisal, physical architectural inspection, or financial investment advice.*

---

## Author & Portfolio
- **Project**: HomeValue AI
- **Repository**: [https://github.com/your-username/homevalue-ai](https://github.com/your-username/homevalue-ai)
- **Tech Stack**: Python 3.13, Flask, Scikit-learn, SQLite, Chart.js, HTML5/CSS3.
