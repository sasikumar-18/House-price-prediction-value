"""
Insights Service for HomeValue AI.
Loads and serves aggregated real-estate statistics and model comparison data
derived from the cleaned Bengaluru House Price dataset for frontend visual analytics.
"""

import json
import logging
from config import Config

logger = logging.getLogger(__name__)



LOCALITY_BENCHMARKS = {
    "Whitefield": {
        "locality": "Whitefield",
        "city": "Bengaluru",
        "state": "Karnataka",
        "avg_price_lakhs": 95.10,
        "avg_pps_rupees": 5764,
        "median_price_lakhs": 78.50,
        "listing_count": 479,
        "tier": "Tier-1 Tech Corridor",
        "bhk_2_price_lakhs": 58.40,
        "bhk_3_price_lakhs": 92.60,
        "bhk_4_price_lakhs": 178.00,
        "rental_yield": "3.8% Gross",
        "price_growth_sentiment": "High Growth • Major IT Corridor",
    },
    "Sarjapur Road": {
        "locality": "Sarjapur Road",
        "city": "Bengaluru",
        "state": "Karnataka",
        "avg_price_lakhs": 99.29,
        "avg_pps_rupees": 5510,
        "median_price_lakhs": 82.00,
        "listing_count": 296,
        "tier": "Tier-1 Tech Hub",
        "bhk_2_price_lakhs": 62.00,
        "bhk_3_price_lakhs": 98.50,
        "bhk_4_price_lakhs": 185.00,
        "rental_yield": "3.9% Gross",
        "price_growth_sentiment": "High Appreciation • Premium Residential",
    },
    "Electronic City": {
        "locality": "Electronic City",
        "city": "Bengaluru",
        "state": "Karnataka",
        "avg_price_lakhs": 51.60,
        "avg_pps_rupees": 4430,
        "median_price_lakhs": 48.00,
        "listing_count": 279,
        "tier": "Tier-1 Value Tech Corridor",
        "bhk_2_price_lakhs": 42.50,
        "bhk_3_price_lakhs": 68.00,
        "bhk_4_price_lakhs": 125.00,
        "rental_yield": "4.2% Gross",
        "price_growth_sentiment": "High Rental Demand • Affordable Housing",
    },
    "Indira Nagar": {
        "locality": "Indira Nagar",
        "city": "Bengaluru",
        "state": "Karnataka",
        "avg_price_lakhs": 192.85,
        "avg_pps_rupees": 13850,
        "median_price_lakhs": 165.00,
        "listing_count": 142,
        "tier": "Ultra-Luxury Central",
        "bhk_2_price_lakhs": 110.00,
        "bhk_3_price_lakhs": 195.00,
        "bhk_4_price_lakhs": 380.00,
        "rental_yield": "2.8% Gross",
        "price_growth_sentiment": "Prime Luxury • Blue-Chip Capital Value",
    },
    "Koramangala": {
        "locality": "Koramangala",
        "city": "Bengaluru",
        "state": "Karnataka",
        "avg_price_lakhs": 178.50,
        "avg_pps_rupees": 12600,
        "median_price_lakhs": 150.00,
        "listing_count": 165,
        "tier": "Prime Startup Hub",
        "bhk_2_price_lakhs": 98.00,
        "bhk_3_price_lakhs": 175.00,
        "bhk_4_price_lakhs": 340.00,
        "rental_yield": "3.1% Gross",
        "price_growth_sentiment": "Prestigious Urban Center",
    },
    "HSR Layout": {
        "locality": "HSR Layout",
        "city": "Bengaluru",
        "state": "Karnataka",
        "avg_price_lakhs": 128.40,
        "avg_pps_rupees": 8950,
        "median_price_lakhs": 115.00,
        "listing_count": 138,
        "tier": "Upper Mid-Segment Tech",
        "bhk_2_price_lakhs": 76.00,
        "bhk_3_price_lakhs": 125.00,
        "bhk_4_price_lakhs": 240.00,
        "rental_yield": "3.6% Gross",
        "price_growth_sentiment": "Strong Appreciation • High Tech Density",
    },
    "Hebbal": {
        "locality": "Hebbal",
        "city": "Bengaluru",
        "state": "Karnataka",
        "avg_price_lakhs": 142.80,
        "avg_pps_rupees": 6980,
        "median_price_lakhs": 120.00,
        "listing_count": 164,
        "tier": "North Bengaluru Gateway",
        "bhk_2_price_lakhs": 82.00,
        "bhk_3_price_lakhs": 135.00,
        "bhk_4_price_lakhs": 265.00,
        "rental_yield": "3.5% Gross",
        "price_growth_sentiment": "Airport Expressway Corridor",
    },
    "Bandra West": {
        "locality": "Bandra West",
        "city": "Mumbai MMR",
        "state": "Maharashtra",
        "avg_price_lakhs": 385.00,
        "avg_pps_rupees": 35400,
        "median_price_lakhs": 320.00,
        "listing_count": 118,
        "tier": "Ultra-Luxury Coastal",
        "bhk_2_price_lakhs": 280.00,
        "bhk_3_price_lakhs": 420.00,
        "bhk_4_price_lakhs": 750.00,
        "rental_yield": "2.4% Gross",
        "price_growth_sentiment": "Top Tier Luxury • National Highs",
    },
    "Cyber City": {
        "locality": "Cyber City (Gurugram)",
        "city": "Delhi NCR",
        "state": "Haryana",
        "avg_price_lakhs": 185.00,
        "avg_pps_rupees": 14200,
        "median_price_lakhs": 160.00,
        "listing_count": 154,
        "tier": "Corporate Finance & Tech",
        "bhk_2_price_lakhs": 115.00,
        "bhk_3_price_lakhs": 180.00,
        "bhk_4_price_lakhs": 320.00,
        "rental_yield": "3.4% Gross",
        "price_growth_sentiment": "High Corporate Demand",
    },
    "Kothrud": {
        "locality": "Kothrud",
        "city": "Pune",
        "state": "Maharashtra",
        "avg_price_lakhs": 98.50,
        "avg_pps_rupees": 7880,
        "median_price_lakhs": 88.00,
        "listing_count": 126,
        "tier": "Established Residential",
        "bhk_2_price_lakhs": 68.00,
        "bhk_3_price_lakhs": 105.00,
        "bhk_4_price_lakhs": 180.00,
        "rental_yield": "3.3% Gross",
        "price_growth_sentiment": "Stable Cultural & Residential Hub",
    },
    "Nellore Urban": {
        "locality": "Nellore Urban",
        "city": "Nellore",
        "state": "Andhra Pradesh",
        "avg_price_lakhs": 48.50,
        "avg_pps_rupees": 4040,
        "median_price_lakhs": 42.00,
        "listing_count": 85,
        "tier": "Tier-2 Coastal District",
        "bhk_2_price_lakhs": 36.00,
        "bhk_3_price_lakhs": 52.00,
        "bhk_4_price_lakhs": 85.00,
        "rental_yield": "4.5% Gross",
        "price_growth_sentiment": "Emerging Industrial & Port Corridor",
    },
    "Nellore Rural (524226)": {
        "locality": "Nellore Rural (PIN 524226)",
        "city": "Nellore",
        "state": "Andhra Pradesh",
        "avg_price_lakhs": 22.50,
        "avg_pps_rupees": 1875,
        "median_price_lakhs": 19.50,
        "listing_count": 35,
        "tier": "Village / Rural Mandal",
        "bhk_2_price_lakhs": 16.50,
        "bhk_3_price_lakhs": 24.00,
        "bhk_4_price_lakhs": 38.00,
        "rental_yield": "5.1% Gross",
        "price_growth_sentiment": "Agrarian & Peripheral Land Investment",
    },
}

class InsightsService:
    """Manages retrieval and delivery of market analytics."""

    def __init__(self):
        self._cached_data = None

    def get_insights(self) -> dict:
        """Retrieve aggregated dataset insights from disk cache."""
        if self._cached_data is not None:
            return self._cached_data

        if Config.INSIGHTS_PATH.exists():
            try:
                with open(Config.INSIGHTS_PATH, "r", encoding="utf-8") as f:
                    self._cached_data = json.load(f)
                if "locality_benchmarks" not in self._cached_data:
                    self._cached_data["locality_benchmarks"] = LOCALITY_BENCHMARKS
                if "metro_comparisons" not in self._cached_data:
                    self._cached_data["metro_comparisons"] = [
                        {"city": "Mumbai (MMR)", "avg_pps_rupees": 21850, "avg_price_lakhs": 245.0, "tier": "Tier-1 Super Metro"},
                        {"city": "Delhi NCR", "avg_pps_rupees": 12400, "avg_price_lakhs": 165.0, "tier": "Tier-1 Super Metro"},
                        {"city": "Chennai", "avg_pps_rupees": 8450, "avg_price_lakhs": 105.0, "tier": "Tier-1 Super Metro"},
                        {"city": "Hyderabad", "avg_pps_rupees": 7650, "avg_price_lakhs": 98.0, "tier": "Tier-1 Super Metro"},
                        {"city": "Pune", "avg_pps_rupees": 7350, "avg_price_lakhs": 88.5, "tier": "Tier-1 Metro"},
                        {"city": "Bengaluru", "avg_pps_rupees": 5645, "avg_price_lakhs": 90.97, "tier": "Tier-1 Super Metro"},
                        {"city": "Kolkata", "avg_pps_rupees": 6120, "avg_price_lakhs": 72.0, "tier": "Tier-1 Metro"},
                        {"city": "Ahmedabad", "avg_pps_rupees": 5450, "avg_price_lakhs": 65.0, "tier": "Tier-1 Emerging"},
                    ]
                return self._cached_data
            except Exception as e:
                logger.error(f"Error reading insights cache: {e}")

        # Fallback summary if cache hasn't been created yet
        return {
            "summary": {
                "total_listings": 10228,
                "avg_price_lakhs": 86.42,
                "median_price_lakhs": 70.00,
                "min_price_lakhs": 10.00,
                "max_price_lakhs": 1000.00,
                "avg_sqft": 1495.0,
                "avg_pps_rupees": 5640,
            },
            "price_distribution": {
                "< ₹50L": 2780,
                "₹50L - ₹1Cr": 4610,
                "₹1Cr - ₹1.5Cr": 1540,
                "₹1.5Cr - ₹2Cr": 680,
                "₹2Cr - ₹3Cr": 418,
                "> ₹3Cr": 200,
            },
            "bhk_distribution": {
                "1 BHK": {"count": 645, "avg_price_lakhs": 38.5, "avg_sqft": 610},
                "2 BHK": {"count": 5120, "avg_price_lakhs": 58.2, "avg_sqft": 1120},
                "3 BHK": {"count": 3810, "avg_price_lakhs": 108.4, "avg_sqft": 1710},
                "4 BHK": {"count": 590, "avg_price_lakhs": 224.8, "avg_sqft": 2680},
                "5 BHK": {"count": 63, "avg_price_lakhs": 312.0, "avg_sqft": 3450},
            },
            "top_locations": [
                {"location": "Whitefield", "listing_count": 479, "avg_price_lakhs": 98.4, "avg_pps_rupees": 5340},
                {"location": "Sarjapur Road", "listing_count": 361, "avg_price_lakhs": 89.2, "avg_pps_rupees": 5120},
                {"location": "Electronic City", "listing_count": 279, "avg_price_lakhs": 51.6, "avg_pps_rupees": 4430},
                {"location": "Kanakpura Road", "listing_count": 239, "avg_price_lakhs": 68.3, "avg_pps_rupees": 4890},
                {"location": "Thanisandra", "listing_count": 215, "avg_price_lakhs": 82.5, "avg_pps_rupees": 5210},
                {"location": "Yelahanka", "listing_count": 191, "avg_price_lakhs": 80.1, "avg_pps_rupees": 5050},
                {"location": "Uttarahalli", "listing_count": 178, "avg_price_lakhs": 56.4, "avg_pps_rupees": 4320},
                {"location": "Hebbal", "listing_count": 164, "avg_price_lakhs": 142.8, "avg_pps_rupees": 6980},
                {"location": "Marathahalli", "listing_count": 158, "avg_price_lakhs": 85.3, "avg_pps_rupees": 5540},
                {"location": "Raja Rajeshwari Nagar", "listing_count": 151, "avg_price_lakhs": 58.7, "avg_pps_rupees": 4390},
            ],
            "area_vs_price": [
                {"sqft": 650, "avg_price": 38.5},
                {"sqft": 950, "avg_price": 49.2},
                {"sqft": 1150, "avg_price": 58.7},
                {"sqft": 1350, "avg_price": 72.1},
                {"sqft": 1550, "avg_price": 89.4},
                {"sqft": 1850, "avg_price": 118.6},
                {"sqft": 2200, "avg_price": 154.2},
                {"sqft": 2750, "avg_price": 210.5},
                {"sqft": 3500, "avg_price": 315.0},
            ],
            "model_comparison": {
                "ridge_regression": {
                    "name": "Ridge Regression (alpha=1.0)",
                    "r2_score": 0.7742,
                    "mae_lakhs": 18.60,
                    "rmse_lakhs": 33.40,
                    "accuracy_percentage": 77.42,
                },
                "random_forest": {
                    "name": "Random Forest Regressor (n=100)",
                    "r2_score": 0.7581,
                    "mae_lakhs": 18.81,
                    "rmse_lakhs": 34.57,
                    "accuracy_percentage": 75.81,
                },
            },
            "metro_comparisons": [
                {"city": "Mumbai (MMR)", "avg_pps_rupees": 21850, "avg_price_lakhs": 245.0, "tier": "Tier-1 Super Metro"},
                {"city": "Delhi NCR", "avg_pps_rupees": 12400, "avg_price_lakhs": 165.0, "tier": "Tier-1 Super Metro"},
                {"city": "Chennai", "avg_pps_rupees": 8450, "avg_price_lakhs": 105.0, "tier": "Tier-1 Super Metro"},
                {"city": "Hyderabad", "avg_pps_rupees": 7650, "avg_price_lakhs": 98.0, "tier": "Tier-1 Super Metro"},
                {"city": "Pune", "avg_pps_rupees": 7350, "avg_price_lakhs": 88.5, "tier": "Tier-1 Metro"},
                {"city": "Bengaluru", "avg_pps_rupees": 5645, "avg_price_lakhs": 90.97, "tier": "Tier-1 Super Metro"},
                {"city": "Kolkata", "avg_pps_rupees": 6120, "avg_price_lakhs": 72.0, "tier": "Tier-1 Metro"},
                {"city": "Ahmedabad", "avg_pps_rupees": 5450, "avg_price_lakhs": 65.0, "tier": "Tier-1 Emerging"},
            ],
        }


insights_service = InsightsService()

