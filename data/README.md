# Bengaluru House Price Dataset

## Overview & Source
This dataset contains real-estate listings from Bengaluru (Bangalore), Karnataka, India. It includes historical property listings with location, carpet/super-built-up area, bedroom count (BHK), bathroom count, and property price.

- **Primary Source**: Kaggle Bengaluru House Price Data (Amit Parnerkar / Real Estate Analytics)
- **URL**: [https://www.kaggle.com/datasets/amitabhdev/bengaluru-house-price-data](https://www.kaggle.com/datasets/amitabhdev/bengaluru-house-price-data)
- **License**: CC0: Public Domain (Open Database)
- **File Name**: `Bengaluru_House_Data.csv`
- **Total Initial Records**: 13,320 rows × 9 columns

## Column Schema
| Column Name | Type | Description |
|---|---|---|
| `area_type` | Categorical | Type of area (Super built-up Area, Built-up Area, Plot Area, Carpet Area) |
| `availability` | Categorical | Move-in timeline ('Ready To Move' or target date) |
| `location` | Categorical | Neighborhood/locality within Bengaluru (e.g., Whitefield, Electronic City) |
| `size` | String | Size of the property (e.g., '2 BHK', '4 Bedroom') |
| `society` | Categorical | Housing society or apartment project name (frequently null) |
| `total_sqft` | String/Float | Floor area in square feet. Contains numbers, numeric ranges (e.g., `2100 - 2850`), and non-standard units |
| `bath` | Float | Number of bathrooms |
| `balcony` | Float | Number of balconies |
| `price` | Float | Price of the property in **Lakhs INR** (1 Lakh INR = ₹1,00,000) |

## Model Features
For training the production prediction pipeline, the model focuses on four key inputs:
1. `location`: Locality name (standardized and consolidated)
2. `total_sqft`: Continuous floor area in square feet
3. `bhk`: Number of bedrooms extracted from `size`
4. `bath`: Number of bathrooms

Target Variable:
- `price`: Target property price in Lakhs INR (converted to ₹ for presentation)

## How to Download or Refresh Dataset
If `data/Bengaluru_House_Data.csv` is missing or you wish to re-download the clean raw dataset:

```bash
# Run the automated download command
python -c "import urllib.request, os; os.makedirs('data', exist_ok=True); urllib.request.urlretrieve('https://raw.githubusercontent.com/tejas05in/pwskills-Data_Science_Masters/master/machine%20learning/assignments/Bengaluru_House_Data.csv', 'data/Bengaluru_House_Data.csv')"
```
Or execute the automated training script `python train_model.py` which will automatically download the dataset if missing.
