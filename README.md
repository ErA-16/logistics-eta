# 🚚 Logistics ETA & Delay Risk Prediction API

> A production-ready Machine Learning system that predicts shipment delivery times and flags at-risk orders before they go late — built on real Brazilian e-commerce logistics data.

---

## 📌 Project Overview

Modern logistics companies sit on mountains of shipment data but lack the systems to turn that data into decisions. This project solves two of the most high-impact problems in logistics operations:

1. **ETA Prediction** — Given an order placed right now, how many days will it take to arrive?
2. **Delay Risk Alerts** — For orders already in transit, what is the probability they will miss their estimated delivery date?

The result is a fully functional REST API that any logistics platform, dashboard, or internal tool can call in real time to get ML-powered predictions.

---

## 🎯 Business Problem

Manual ETA estimates are static and inaccurate. Operations teams discover delays only after they happen — leaving no time to intervene, reroute, or proactively update customers. This leads to:

- Eroded customer trust from missed delivery promises
- High volumes of inbound support calls asking "where is my order?"
- No early warning system for shipments that are going off track
- Operational decisions based on gut feel rather than data

This API replaces guesswork with data-driven predictions.

---

## 📊 Dataset

**Source:** [Olist Brazilian E-Commerce Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) — Kaggle

| File | Description |
|---|---|
| `olist_orders_dataset.csv` | Order lifecycle timestamps |
| `olist_order_items_dataset.csv` | Items, sellers, pricing per order |
| `olist_customers_dataset.csv` | Customer location data |
| `olist_sellers_dataset.csv` | Seller location data |
| `olist_products_dataset.csv` | Product dimensions and weight |
| `olist_geolocation_dataset.csv` | ZIP code to GPS coordinate mapping |

**Scale:** 96,413 delivered orders used for training after cleaning.

---

## 🧠 Machine Learning

### Model
- **Algorithm:** XGBoost Regressor
- **Task:** Regression — predict delivery time in days
- **Training Data:** 77,130 orders (80% split)
- **Test Data:** 19,283 orders (20% split)

### Feature Engineering

| Feature | Description | Source |
|---|---|---|
| `distance_km` | Haversine distance between seller and customer ZIP | Geolocation data |
| `carrier_handling_days` | Days from purchase to carrier pickup | Orders |
| `estimated_days` | Original platform delivery estimate | Orders |
| `freight_value` | Shipping cost — proxy for distance | Order items |
| `product_weight_g` | Product weight in grams | Products |
| `product_volume_cm3` | Length × width × height | Products |
| `seller_avg_handling_days` | Seller's historical average handling speed | Aggregated |
| `purchase_dow` | Day of week order was placed | Orders |
| `purchase_month` | Month order was placed | Orders |
| `purchase_hour` | Hour of day order was placed | Orders |
| `is_weekend` | Whether order was placed on a weekend | Orders |
| `route_code` | Encoded seller state → customer state route | Derived |
| `customer_state_enc` | Label encoded customer state | Customers |
| `seller_state_enc` | Label encoded seller state | Sellers |

### Model Performance

| Metric | Value | Interpretation |
|---|---|---|
| **MAE** | 3.76 days | On average, predictions are off by 3.76 days |
| **RMSE** | 5.75 days | Larger errors average around 5.75 days |
| **R²** | 0.53 | Model explains 53% of delivery time variance |

> **Note:** R² of 0.53 is realistic and honest for logistics data. Features like `carrier_handling_days` act as proxies at prediction time (using seller historical averages) since the actual carrier date is not available when an order is first placed.

---

## 🔌 API Endpoints

Base URL (local): `http://localhost:8000`

Interactive docs: `http://localhost:8000/docs`

---

### `GET /`
Health check — confirms API is running.

**Response:**
```json
{
  "message": "Logistics ETA API is running ✓"
}
```

---

### `GET /health`
Returns model version and status.

**Response:**
```json
{
  "status": "healthy",
  "model": "XGBoost ETA v4"
}
```

---

### `POST /predict-eta`
Predicts delivery time for a new order at the moment of purchase.

**Request Body:**
```json
{
  "seller_state": "SP",
  "customer_state": "RJ",
  "seller_zip": 1310,
  "customer_zip": 21941,
  "freight_value": 18.50,
  "product_weight_g": 800,
  "product_volume_cm3": 2400,
  "purchase_datetime": "2026-04-27T10:30:00",
  "seller_id": null
}
```

**Response:**
```json
{
  "predicted_delivery_days": 10,
  "estimated_arrival_date": "2026-05-07",
  "confidence_range": "8 - 12 days",
  "distance_km": 357.5,
  "seller_state": "SP",
  "customer_state": "RJ"
}
```

| Field | Description |
|---|---|
| `predicted_delivery_days` | ML model prediction in days |
| `estimated_arrival_date` | Predicted calendar arrival date |
| `confidence_range` | ±2 day window around prediction |
| `distance_km` | Calculated route distance |

---

### `POST /delay-risk`
Assesses the risk of a shipment already in transit missing its estimated delivery date.

**Request Body:**
```json
{
  "order_id": "ORD-001",
  "seller_state": "SP",
  "customer_state": "AM",
  "seller_zip": 1310,
  "customer_zip": 69050,
  "freight_value": 45.00,
  "product_weight_g": 1200,
  "product_volume_cm3": 3600,
  "purchase_datetime": "2026-04-20T09:00:00",
  "estimated_delivery_date": "2026-04-30T23:59:59",
  "carrier_picked_up": false,
  "days_since_purchase": 7
}
```

**Response:**
```json
{
  "order_id": "ORD-001",
  "risk_score": 100,
  "risk_label": "HIGH",
  "risk_reason": "SP → AM shipment flagged: carrier has not picked up after 7 days, model predicts 15 day(s) beyond original estimate, only 3 day(s) remaining on delivery estimate, long distance route (2691.3km) increases variability.",
  "recommendation": "Contact customer proactively and review rerouting options.",
  "predicted_total_days": 25,
  "estimated_total_days": 10,
  "days_since_purchase": 7,
  "days_remaining_on_estimate": 3,
  "carrier_picked_up": false,
  "distance_km": 2691.3
}
```

**Risk Levels:**

| Score | Label | Meaning | Recommended Action |
|---|---|---|---|
| 0 – 35 | 🟢 LOW | On track | No action needed |
| 36 – 65 | 🟡 MEDIUM | Worth watching | Send customer status update |
| 66 – 100 | 🔴 HIGH | Likely late | Escalate, reroute, contact customer |

---

## 🗄️ Database

All predictions and risk alerts are automatically persisted to **Supabase (PostgreSQL)**.

### Tables

**`eta_predictions`** — stores every ETA prediction made
```
id, created_at, seller_state, customer_state, seller_zip,
customer_zip, freight_value, product_weight_g, product_volume_cm3,
purchase_datetime, predicted_delivery_days, estimated_arrival_date,
confidence_range, distance_km
```

**`risk_alerts`** — stores every delay risk assessment
```
id, created_at, order_id, risk_score, risk_label, risk_reason,
recommendation, predicted_total_days, estimated_total_days,
days_since_purchase, days_remaining_on_estimate,
carrier_picked_up, distance_km
```

---

## 🏗️ Project Structure

```
logistics_eta/
├── app/
│   ├── main.py           # FastAPI application + route definitions
│   ├── predict.py        # ETA prediction logic + feature engineering
│   ├── risk.py           # Delay risk scoring logic
│   ├── database.py       # Supabase client + save functions
│   ├── models/
│   │   ├── eta_model.pkl      # Trained XGBoost model
│   │   ├── features.pkl       # Feature list in training order
│   │   ├── le_cust.pkl        # Customer state label encoder
│   │   └── le_sel.pkl         # Seller state label encoder
│   └── data/
│       ├── olist_orders_dataset.csv
│       ├── olist_order_items_dataset.csv
│       ├── olist_customers_dataset.csv
│       ├── olist_sellers_dataset.csv
│       ├── olist_products_dataset.csv
│       └── olist_geolocation_dataset.csv
└── notebooks/
    └── eda.ipynb         # Full EDA + model training notebook
```

---

## ⚙️ Tech Stack

| Layer | Tool | Purpose |
|---|---|---|
| ML Model | XGBoost | Gradient boosting regression |
| Data Processing | Pandas, NumPy | Feature engineering + cleaning |
| Model Serialization | Joblib | Save/load trained model |
| API Framework | FastAPI | REST API layer |
| API Server | Uvicorn | ASGI server |
| Database | Supabase (PostgreSQL) | Persist predictions + alerts |
| Validation | Pydantic | Request schema validation |

---

## 🚀 Running Locally

### 1. Clone the repository
```bash
git clone https://github.com/ErA-16/logistics-eta.git
cd logistics-eta
```

### 2. Create and activate virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Add your Supabase credentials
Open `app/database.py` and replace with your own:
```python
SUPABASE_URL = "your-supabase-url"
SUPABASE_KEY = "your-supabase-secret-key"
```

### 5. Download the dataset
Download from [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and place all CSVs in `app/data/`

### 6. Train the model
Open and run all cells in `notebooks/eda.ipynb`

### 7. Start the API
```bash
cd app
uvicorn main:app --reload
```

### 8. Open interactive docs
```
http://localhost:8000/docs
```

---

## 📦 Requirements

Create a `requirements.txt` in your `app/` folder:

```
fastapi
uvicorn
pandas
numpy
scikit-learn
xgboost
joblib
supabase
pydantic
```

---

## 📈 How It Works in Production

```
Customer places order
        ↓
POST /predict-eta fires immediately
ETA saved to Supabase → shown to customer
        ↓
Every 24 hours, background job calls POST /delay-risk
on every active shipment
        ↓
Score ≥ 66 → operations team gets alerted
Score 36–65 → monitoring flag raised
Score < 36 → no action needed
        ↓
Team intervenes early — reroutes, contacts customer
before the delay becomes a complaint
```

---

## 🔮 Future Improvements

- [ ] Remove dependency on `carrier_handling_days` at prediction time by building a separate seller handling prediction model
- [ ] Add `POST /batch-predict` endpoint for scoring multiple orders at once
- [ ] Integrate real-time weather API as additional delay signal
- [ ] Build scheduled background job for automatic daily risk scoring
- [ ] Add authentication layer to API endpoints
- [ ] Deploy backend to Railway for public access

---

## 👤 Author

**Taiwo Oni**
ML Engineer | Python | FastAPI | XGBoost | Supabase

[GitHub](https://github.com/ErA-16)

---

## 📄 License

MIT License — free to use, modify and distribute.
