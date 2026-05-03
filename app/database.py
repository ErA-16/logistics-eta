import os
from supabase import create_client
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def save_eta_prediction(prediction: dict, order_data: dict):
    try:
        data = {
            "seller_state"            : order_data.get("seller_state"),
            "customer_state"          : order_data.get("customer_state"),
            "seller_zip"              : order_data.get("seller_zip"),
            "customer_zip"            : order_data.get("customer_zip"),
            "freight_value"           : order_data.get("freight_value"),
            "product_weight_g"        : order_data.get("product_weight_g"),
            "product_volume_cm3"      : order_data.get("product_volume_cm3"),
            "purchase_datetime"       : str(order_data.get("purchase_datetime")),
            "predicted_delivery_days" : prediction.get("predicted_delivery_days"),
            "estimated_arrival_date"  : prediction.get("estimated_arrival_date"),
            "confidence_range"        : prediction.get("confidence_range"),
            "distance_km"             : prediction.get("distance_km"),
        }
        supabase.table("eta_predictions").insert(data).execute()
    except Exception as e:
        print(f"Supabase save error (eta): {e}")

def save_risk_alert(alert: dict):
    try:
        data = {
            "order_id"                  : alert.get("order_id"),
            "risk_score"                : alert.get("risk_score"),
            "risk_label"                : alert.get("risk_label"),
            "risk_reason"               : alert.get("risk_reason"),
            "recommendation"            : alert.get("recommendation"),
            "predicted_total_days"      : alert.get("predicted_total_days"),
            "estimated_total_days"      : alert.get("estimated_total_days"),
            "days_since_purchase"       : alert.get("days_since_purchase"),
            "days_remaining_on_estimate": alert.get("days_remaining_on_estimate"),
            "carrier_picked_up"         : alert.get("carrier_picked_up"),
            "distance_km"               : alert.get("distance_km"),
        }
        supabase.table("risk_alerts").insert(data).execute()
    except Exception as e:
        print(f"Supabase save error (risk): {e}")