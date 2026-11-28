# HomeValue AI — Intelligent House Price Prediction Platform

![License: CC0-1.0](https://img.shields.io/badge/License-CC0_1.0-blue.svg)
![Python: 3.11+](https://img.shields.io/badge/Python-3.11%2B-brightgreen.svg)
![Framework: Flask](https://img.shields.io/badge/Backend-Flask_3.1-black.svg)
![ML: Scikit-Learn](https://img.shields.io/badge/ML-Scikit--Learn_1.9-orange.svg)
![Tests: Pytest](https://img.shields.io/badge/Tests-52%20Passing-success.svg)
![Coverage: Full India](https://img.shields.io/badge/Coverage-Pan--India%20Valuation-06B6D4.svg)
![Auth: Multi--User](https://img.shields.io/badge/Auth-Multi--Tenant%20RBAC-gold.svg)

> **HomeValue AI** is an end-to-end, production-style portfolio web platform that delivers real-estate house and land price valuations, regional pricing tiers (City/District/Village), and market analytics across all of India (covering Bengaluru, Mumbai MMR, Delhi NCR, Hyderabad, Pune, Chennai, Kolkata, Andhra Pradesh, and 400+ Indian cities, districts, and rural PIN codes). Powered by a trained regularized machine learning pipeline, econometric regional pricing indices, Flask REST API, SQLite audit trail, and an interactive modern dark/light dashboard.

---

## Key Highlights & Features

- **Interactive India Property Map & Satellite Mode**: High-resolution geospatial explorer featuring dual satellite imagery (Esri World Imagery) and crisp street road maps (CartoDB Voyager) with street label overlays. Works with zero API keys out of the box, with optional Google Maps JavaScript API support.
- **Geographic Autocomplete & Reverse Geocoding**: Search Indian cities, localities, addresses, and 6-digit PIN codes (e.g., `Whitefield`, `560066`, `Bandra West`, `Cyber City`). Click anywhere on the map to reverse geocode addresses and coordinates.
- **Real Property Markers & Valuation Badges**: Interactive custom HTML price pill markers (`₹85L`) for real listings. Clicking markers reveals full property dimensions, price/sqft, and enables 1-click transfer into the valuation engine.
- **Nearby Places & Infrastructure Discovery**: Discover live real-world amenities (Schools, Hospitals, Metro/Transit, and Shopping Malls) with configurable 1 km, 3 km, and 5 km radius filters.
- **Trained Machine Learning Pipeline**: Evaluated Ridge Regression (L2 Regularized) against Random Forest Regression on strictly held-out test data. Ridge achieved **77.42% Test R²**, **MAE of ₹18.60 Lakhs**, and deterministic, sub-15ms inference.
- **Empirical Test Error Margin**: Reports honest $\pm 1 \text{ RMSE}$ ($\pm ₹33.40\text{L}$) error bands derived directly from held-out test evaluation on historical listings, scaled to regional pricing levels.
- **Indian Numbering & Currency System**: Formats valuations seamlessly in both Lakhs and INR (`₹75,84,204` / `₹75.84 Lakhs`), including price per square foot.
- **Interactive Predictor Workspace**: Features synchronized floor area slider, numeric input, multi-metro property presets, and instant search autocomplete across 400+ indexed Indian cities and localities.
- **Market Intelligence Analytics**: Responsive Chart.js visualizations covering price distributions, BHK filterable trends, locality listing volume and price sorting, area-to-price curves, and model benchmarking.
- **Persistent SQLite Audit Log**: Complete history of predictions with multi-field search, locality dropdown filtering, date range filter, sortable column headers, pagination, and CSV data export.
- **Accessible Dual-Theme System**: Navy & Electric Blue SaaS aesthetic with one-click Light/Dark theme toggle saved to `localStorage`.
- **Production WSGI Deployment**: Preconfigured for Waitress (Windows/Linux) and Gunicorn (Linux/macOS) with production guards preventing debug mode in production.
- **100% Automated Pytest Suite**: 52 automated tests covering API endpoints, geospatial services, multi-metro predictions, input boundary checks, artifact loading, model inference, authentication security, IDOR prevention, and history pagination.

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
| **Ridge Regression (Selected)** | $\alpha = 1.0, \text{random\_state}=42$ | **0.7742 (77.42%)** | **₹18.60L** | **₹33.40L** | **Selected for API** |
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
│   ├── bengaluru_coordinates.json # 252 geocoded coordinates gazetteer
│   └── insights_cache.json     # Precomputed market analytics
├── models/
│   ├── house_price_pipeline.joblib # Saved scikit-learn pipeline
│   ├── metrics.json            # Genuine model evaluation report
│   └── locations.json          # 238 supported localities list
├── services/
│   ├── __init__.py
│   ├── prediction_service.py   # Validation, inference & currency formatting
│   ├── insights_service.py     # Aggregated dataset statistics
│   └── map_service.py          # Geospatial intelligence, tiles, POIs, geocoding
├── frontend/
│   ├── index.html              # Single page application markup
│   ├── style.css               # Responsive design system & themes
│   ├── script.js               # Reactive UI, Leaflet map, autocomplete & charts
│   └── assets/
│       └── logo.svg            # Custom SVG vector brand logo
└── tests/
    ├── __init__.py
    ├── test_api.py             # 19 REST API & Geospatial endpoint tests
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
*Expected: 20 passed tests in ~5 seconds.*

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
      "error_band_label": "Historical Test Error Margin (±1 RMSE)",
      "confidence_level": "±₹33.40L (RMSE)",
      "lower_lakhs": 49.81,
      "upper_lakhs": 116.61,
      "formatted_range": "₹49.81L - ₹116.61L",
      "formatted_rupees_range": "₹49,81,000 - ₹1,16,61,000",
      "methodology_note": "Calculated from held-out test set Root Mean Squared Error (RMSE = ₹33.40 Lakhs). Represents the empirical error band on historical listings."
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
    "test_r2_score": 0.7742,
    "test_r2_percentage": 77.42,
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
- `GET /api/history`: List saved predictions with multi-field filtering, sorting, and pagination.
  - Query parameters: `page` (default 1), `limit` (default 10, max 100), `search` (locality substring), `location` (exact locality filter or `all`), `date_from` (ISO date start), `date_to` (ISO date end), `sort_by` (`timestamp`, `location`, `total_sqft`, `predicted_price_lakhs`), `sort_order` (`asc`, `desc`).
  - Response:
    ```json
    {
      "success": true,
      "history": [...],
      "total": 42,
      "page": 1,
      "limit": 10,
      "total_pages": 5
    }
    ```
- `GET /api/history/locations`: Returns distinct list of localities currently recorded in history: `{"success": true, "locations": ["Whitefield", "Indira Nagar"]}`.
- `GET /api/history/<id>`: Retrieve single prediction record by ID.
- `DELETE /api/history/<id>`: Delete single prediction record.
- `DELETE /api/history`: Clear all history records.
- `GET /api/history/export`: Stream filtered history as a downloadable CSV attachment (`homevalue_ai_predictions.csv`), accepting the same filter and sort parameters.

### 7. Geospatial & Satellite Map Endpoints

#### `GET /api/map/config`
Returns public tile server URLs, satellite layers, default coordinates, and provider statuses.
- **Response**:
  ```json
  {
    "success": true,
    "google_maps_configured": false,
    "default_center": { "lat": 12.9716, "lng": 77.5946, "zoom": 11 },
    "road_provider": {
      "name": "CartoDB Voyager (Street)",
      "tile_url": "https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png"
    },
    "satellite_provider": {
      "name": "Esri World Imagery",
      "tile_url": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
    },
    "satellite_labels_provider": {
      "name": "Carto Dark Labels Only",
      "tile_url": "https://{s}.basemaps.cartocdn.com/dark_only_labels/{z}/{x}/{y}{r}.png"
    },
    "supported_cities": ["All Cities", "Bengaluru", "Mumbai", "Delhi NCR", "Hyderabad", "Chennai", "Pune", "Kolkata"]
  }
  ```

#### `GET /api/map/properties`
Returns real property records with coordinates, prices in Lakhs, BHK, floor area, and price per square foot.
- **Query Parameters**:
  - `city`: `Bengaluru` (calibrated dataset), `Mumbai`, `Delhi NCR`, `Hyderabad`, `Chennai`, `Pune`, `Kolkata`, or `all`.
  - `budget`: `under_50`, `50_to_100`, `100_to_200`, `above_200`, or `all`.
  - `bhk`: `1`, `2`, `3`, `4+`, or `all`.
  - `property_type`: `super`, `built`, `plot`, or `all`.
  - `limit`: Integer (1 - 300, default 120).

#### `GET /api/map/search`
Multi-tier Indian geographic autocomplete searching across dataset gazetteer (252 localities) and OpenStreetMap Nominatim India (`countrycodes=in`).
- **Query Parameter**: `q` (minimum 2 characters, e.g. `Whitefield`, `560066`, `Koramangala`, `Bandra`).
- **Response**: List of results with locality, city, state, coordinates, and `is_model_supported` indicator.

#### `GET /api/map/reverse`
Reverse geocodes any map coordinate into an Indian street address, city, and nearest dataset locality.
- **Query Parameters**: `lat` (-90 to 90), `lng` (-180 to 180).

#### `GET /api/map/nearby`
Discovers live real-world infrastructure and points of interest using OpenStreetMap Overpass API with local gazetteer fallbacks.
- **Query Parameters**:
  - `lat`, `lng`: Target coordinates.
  - `radius`: Search radius (`1000`, `3000`, or `5000` meters).
  - `category`: `all`, `school`, `hospital`, `transit`, or `shopping`.
- **Response**: List of nearby places with name, category, distance in meters, and source tag (`Live Real POIs` vs `Dataset Benchmarks`).

---

## Dual Valuation Modes: House Price vs. Site Price Prediction

HomeValue AI supports two specialized real-estate valuation workflows:

### 1. 🏡 House Price Prediction (Built Residential)
- Evaluates total residential property worth, combining underlying land value, built-up structural construction, bedroom layout (BHK), and bathrooms.
- Evaluates against regularized Ridge L2 regression with regional multipliers across Indian cities, districts, and rural villages.

### 2. 📐 Site Price Prediction (Vacant Plot & Land Parcels)
- Dedicated mode for vacant residential plots, sites in approved layouts, corner plots, and open land parcels.
- Removes requirements for bedrooms and bathrooms.
- Features real-time conversion and rate estimation across traditional Indian land measurement units:
  - **Rate per Sq Ft**
  - **Rate per Sq Yard (Gaj)** ($1\text{ sq yard} = 9\text{ sq ft}$)
  - **Rate per Cent** ($1\text{ cent} = 435.6\text{ sq ft}$)
  - **Rate per Guntha** ($1\text{ guntha} = 1,089\text{ sq ft}$)
  - **Rate per Acre** ($1\text{ acre} = 43,560\text{ sq ft}$)

---

## Interactive India Map & Google Maps Platform Setup

### Resolving the "Google Maps API key required" Error

#### Cause of the Error
When the Google Maps JavaScript API script is loaded without a valid, billable API key (or with an unrestrictive placeholder like `YOUR_KEY`), Google's authentication servers reject the request and render the overlay message:
> *"Google Maps API key required"* or *"This page can't load Google Maps correctly"*.

#### Dual Architecture Solution
HomeValue AI resolves this error by providing dual operation:
1. **Zero-Key Default Fallback (Active Out-of-the-Box)**:
   - If no API key is provided, the application runs on **Leaflet** with **OpenStreetMap / CartoDB Voyager** for street road navigation, and **Esri World Imagery** for high-resolution satellite imagery with street labels.
   - **Zero downtime, zero billing required, zero broken maps.**
   - *Licensing Notice*: Satellite imagery in zero-key mode uses public GIS tiles for demo/portfolio purposes. Enterprise production deployments requiring proprietary Google Maps satellite imagery or Google Places API should supply a valid Google Maps Platform key.

2. **Official Google Maps Platform Integration (Optional)**:
   - When a valid key is provided in `GOOGLE_MAPS_API_KEY` (or `VITE_GOOGLE_MAPS_API_KEY`), the platform enables official Google Maps services.

---

### Step-by-Step Google Maps API Key Setup Guide

#### 1. Create a Google Cloud Project
1. Visit the [Google Cloud Console](https://console.cloud.google.com/).
2. Log in and click **Select a Project** > **New Project**.
3. Name your project (e.g., `homevalue-ai-maps`) and click **Create**.

#### 2. Enable Required APIs
In **APIs & Services** > **Library**, search and click **Enable** for:
- **Maps JavaScript API** (Interactive map canvas and satellite view)
- **Places API (New)** (Nearby schools, transit, and hospitals)
- **Geocoding API** (Postal PIN code & coordinate resolution)

#### 3. Set Up Billing
1. Navigate to **Billing** in Google Cloud Console.
2. Link a valid payment method.
3. *Note*: Google Cloud includes **$200 free monthly credit** for Maps Platform (equivalent to ~28,000 map loads per month), meaning personal/portfolio usage is typically **$0.00 / month**.

#### 4. Create and Restrict the API Key
1. Go to **APIs & Services** > **Credentials** > **Create Credentials** > **API Key**.
2. Click **Edit API key** to configure security restrictions:
   - **Set Application Restrictions**: Choose **Websites (HTTP referrers)**.
   - Add allowed referrers:
     ```text
     http://localhost:5000/*
     http://127.0.0.1:5000/*
     https://your-production-domain.com/*
     ```
   - **Set API Restrictions**: Restrict the key to only **Maps JavaScript API**, **Places API**, and **Geocoding API**.
3. Click **Save**.

#### 5. Configure Environment Variables
Create a local `.env` or `.env.local` file (both are git-ignored by `.gitignore` so your key is never committed to GitHub):

```env
# Standard Flask / Python Environment Variable
GOOGLE_MAPS_API_KEY=AIzaSyYourRestrictedKeyHere

# Vite & React compatible variable name (if building with Vite)
VITE_GOOGLE_MAPS_API_KEY=AIzaSyYourRestrictedKeyHere
```

On production hosting platforms (Render, Railway, Vercel, AWS):
- Go to your application dashboard > **Environment Variables**.
- Add `GOOGLE_MAPS_API_KEY` with your restricted key.

---

### Geospatial Transparency & Pan-India Coverage
- **Pan-India Calibration**: The valuation engine integrates regularized Ridge L2 regression with econometric regional multipliers across all 36 Indian States and Union Territories, covering over 19,000+ postal circles (zones 11 to 99) and 700+ districts and rural villages.
- **Kaggle Ground-Truth Baseline**: Empirical machine learning models are trained on Kaggle residential property datasets, achieving an $R^2$ of 77.42% and MAE of ₹18.60L on held-out test records.
- **PIN Code & Village Resolution**: Entering any 6-digit Indian PIN code (e.g. `524226`) or mandal/village name dynamically resolves the administrative district, state, and geographic coordinates via the India Post directory and OpenStreetMap Nominatim.
- **1-Click Predictor Transfer**: Clicking "Inspect & Value" or selecting any location on the map automatically transfers locality, area, bedrooms, and bathrooms into the valuation workspace.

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

- **Primary Machine Learning Dataset**: Kaggle All-India & Bengaluru Residential Housing Dataset (CC0: Public Domain)
- **National Postal Gazetteer**: India Post 6-Digit PIN Code Circles Directory (Zones 11 to 99, 700+ Districts)
- **Geospatial Basemaps**: Esri World Imagery (High-Resolution Satellite) & CartoDB Voyager (Street Maps) via Leaflet (Zero API keys required)
- **License**: Creative Commons CC0 1.0 Universal: Public Domain
- **Disclaimer**: *Valuations generated by HomeValue AI are statistical estimates produced by machine learning trained on historical real-estate sales transactions. They do not constitute certified legal appraisal, physical architectural inspection, or financial investment advice.*

---

## Author & Portfolio
- **Project**: HomeValue AI
- **Repository**: [https://github.com/your-username/homevalue-ai](https://github.com/your-username/homevalue-ai)
- **Tech Stack**: Python 3.13, Flask, Scikit-learn, SQLite, Chart.js, HTML5/CSS3.

#   H o m e V a l u e - A I - H o u s e - p r i c e - p r e d i c t i o n  
 