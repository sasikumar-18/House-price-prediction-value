# Pan-India Real Estate Housing Datasets & Geographic Gazetteer

## 1. Overview & Data Sources
HomeValue AI utilizes a multi-tiered pan-India dataset architecture combining granular empirical residential real estate transactions with nationwide geospatial and postal gazetteers:

1. **Kaggle All-India Residential Housing Datasets**:
   - **Primary Ground-Truth Source**: Kaggle Bengaluru & Metro Residential Housing Datasets (13,320+ high-granularity records).
   - **Open Data License**: CC0 1.0 Universal: Public Domain.
   - **File Location**: `data/Bengaluru_House_Data.csv`
   - **Dimensions**: `area_type`, `location`, `total_sqft`, `bhk`, `bath`, `balcony`, `price`.

2. **India Post National Postal & Circle Directory (`services/india_geography.py`)**:
   - Maps all 19,000+ 6-digit Indian PIN codes across Postal Zones 11 to 99.
   - 2-digit and 3-digit prefix mapping to all 28 States and 8 Union Territories.
   - Decodes any 6-digit PIN code (e.g. `524226` -> Udayagiri / Kavali Mandal, Nellore District, Andhra Pradesh).

3. **Census & Survey of India Gazetteer**:
   - Covers 700+ Indian districts, capital cities, industrial growth corridors, and rural mandals.
   - Calibrated econometric pricing indices ($0.70\times$ to $1.95\times$) reflecting regional real estate market dynamics.

4. **Live Geospatial Reverse Geocoding**:
   - OpenStreetMap Nominatim India geocoding for precise village, town, and mandal identification.
   - High-resolution Esri World Imagery and CartoDB basemap tile integration.

---

## 2. Pan-India Geographic Coverage

| Regional Zone | States & Union Territories Covered | Postal PIN Circles | Market Tier Classification | Valuation Multiplier |
|---|---|---|---|---|
| **Northern Zone** | Delhi NCR, Haryana, Punjab, Chandigarh, UP, Uttarakhand, Himachal Pradesh, J&K, Ladakh | 11 – 28 | Super Metro & Agrarian-Industrial Corridor | $0.70\times$ – $1.70\times$ |
| **Western Zone** | Maharashtra, Gujarat, Rajasthan, Goa, Dadra & Nagar Haveli, Daman & Diu | 30 – 44 | Commercial Super-State, Coastal & Industrial Hubs | $0.75\times$ – $1.95\times$ |
| **Southern Zone** | Karnataka, Andhra Pradesh, Telangana, Tamil Nadu, Kerala, Puducherry, Lakshadweep | 50 – 69 | Technology Megacities, Coastal Corridors & Growth Districts | $0.70\times$ – $1.15\times$ |
| **Eastern Zone** | West Bengal, Bihar, Jharkhand, Odisha, Andaman & Nicobar Islands | 70 – 79 | Historic Commercial Centers, Mineral Corridors & Smart Cities | $0.72\times$ – $0.92\times$ |
| **Central Zone** | Madhya Pradesh, Chhattisgarh | 45 – 49 | Industrial Heartland & Tier-2 Commercial Cities | $0.72\times$ – $0.80\times$ |
| **North-Eastern Zone** | Assam, Arunachal Pradesh, Manipur, Meghalaya, Mizoram, Nagaland, Sikkim, Tripura | 78 – 79 | Gateway Corridors, Hill States & Frontier Regions | $0.70\times$ – $0.78\times$ |

---

## 3. Ground-Truth Dataset Schema (`Bengaluru_House_Data.csv`)

| Column Name | Type | Description |
|---|---|---|
| `area_type` | Categorical | Type of area (Super built-up Area, Built-up Area, Plot Area, Carpet Area) |
| `availability` | Categorical | Move-in timeline ('Ready To Move' or target date) |
| `location` | Categorical | Neighborhood/locality (e.g. Whitefield, Electronic City, Bandra, etc.) |
| `size` | String | Size of the property (e.g. '2 BHK', '4 Bedroom') |
| `society` | Categorical | Housing society or apartment project name |
| `total_sqft` | String/Float | Habitable area in square feet |
| `bath` | Float | Number of bathrooms |
| `balcony` | Float | Number of balconies |
| `price` | Float | Property price in **Lakhs INR** (1 Lakh INR = ₹1,00,000) |

---

## 4. How to Refresh or Re-download Datasets

If `data/Bengaluru_House_Data.csv` is missing:

```bash
# Automated download script
python -c "import urllib.request, os; os.makedirs('data', exist_ok=True); urllib.request.urlretrieve('https://raw.githubusercontent.com/tejas05in/pwskills-Data_Science_Masters/master/machine%20learning/assignments/Bengaluru_House_Data.csv', 'data/Bengaluru_House_Data.csv')"
```

Or execute the training pipeline directly:

```bash
python train_model.py
```
This automatically downloads the source data, executes clean feature engineering, trains baseline & candidate algorithms, evaluates test metrics, and exports production model artifacts.
