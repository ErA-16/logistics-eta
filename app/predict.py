import joblib
import numpy as np
import pandas as pd
from math import radians, sin, cos, sqrt, atan2
from datetime import datetime, timedelta

BASE = r'C:\Users\Oni Taiwo\Documents\Data_Science_Projects\logistics_eta\app\models'

model    = joblib.load(f'{BASE}\\eta_model.pkl')
features = joblib.load(f'{BASE}\\features.pkl')
le_cust  = joblib.load(f'{BASE}\\le_cust.pkl')
le_sel   = joblib.load(f'{BASE}\\le_sel.pkl')


geo = pd.read_csv(r'C:\Users\Oni Taiwo\Documents\Data_Science_Projects\logistics_eta\app\data\olist_geolocation_dataset.csv')
geo_agg = geo.groupby('geolocation_zip_code_prefix').agg(
    lat=('geolocation_lat', 'mean'),
    lng=('geolocation_lng', 'mean')
).reset_index()


orders   = pd.read_csv(r'C:\Users\Oni Taiwo\Documents\Data_Science_Projects\logistics_eta\app\data\olist_orders_dataset.csv', parse_dates=['order_purchase_timestamp','order_delivered_carrier_date'])
items    = pd.read_csv(r'C:\Users\Oni Taiwo\Documents\Data_Science_Projects\logistics_eta\app\data\olist_order_items_dataset.csv')

orders_del = orders[orders['order_status'] == 'delivered'].copy()
orders_del['carrier_handling_days'] = (
    orders_del['order_delivered_carrier_date'] - 
    orders_del['order_purchase_timestamp']
).dt.days

seller_map = items[['order_id','seller_id']].drop_duplicates()
orders_del = orders_del.merge(seller_map, on='order_id', how='left')
seller_avg_map = orders_del.groupby('seller_id')['carrier_handling_days'].mean().to_dict()

GLOBAL_AVG_HANDLING = orders_del['carrier_handling_days'].mean()


def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    phi1, phi2 = radians(lat1), radians(lat2)
    dphi       = radians(lat2 - lat1)
    dlambda    = radians(lon2 - lon1)
    a = sin(dphi/2)**2 + cos(phi1)*cos(phi2)*sin(dlambda/2)**2
    return 2 * R * atan2(sqrt(a), sqrt(1 - a))

def get_coords(zip_prefix):
    row = geo_agg[geo_agg['geolocation_zip_code_prefix'] == zip_prefix]
    if row.empty:
        return None, None
    return float(row['lat'].values[0]), float(row['lng'].values[0])

def encode_state(encoder, state):
    if state in encoder.classes_:
        return int(encoder.transform([state])[0])
    return 0

def get_route_code(seller_state, customer_state):
    route = f"{seller_state}_{customer_state}"
    return hash(route) % 10000


def predict_eta(
    seller_state: str,
    customer_state: str,
    seller_zip: int,
    customer_zip: int,
    freight_value: float,
    product_weight_g: float,
    product_volume_cm3: float,
    purchase_datetime: datetime,
    seller_id: str = None
):
    
    lat_sel, lon_sel = get_coords(seller_zip)
    lat_cust, lon_cust = get_coords(customer_zip)

    if lat_sel and lat_cust:
        distance_km = haversine(lat_cust, lon_cust, lat_sel, lon_sel)
    else:
        
        distance_km = 1200.0

    dow        = purchase_datetime.weekday()
    month      = purchase_datetime.month
    hour       = purchase_datetime.hour
    is_weekend = 1 if dow >= 5 else 0

    seller_avg = seller_avg_map.get(seller_id, GLOBAL_AVG_HANDLING) if seller_id else GLOBAL_AVG_HANDLING

    carrier_handling_days = seller_avg

    estimated_days = max(3, round(distance_km / 200))

    cust_enc = encode_state(le_cust, customer_state)
    sel_enc  = encode_state(le_sel, seller_state)

    route_code = get_route_code(seller_state, customer_state)

    feature_vector = pd.DataFrame([{
        'distance_km'              : distance_km,
        'carrier_handling_days'    : carrier_handling_days,
        'estimated_days'           : estimated_days,
        'freight_value'            : freight_value,
        'product_weight_g'         : product_weight_g,
        'product_volume_cm3'       : product_volume_cm3,
        'seller_avg_handling_days' : seller_avg,
        'purchase_dow'             : dow,
        'purchase_month'           : month,
        'purchase_hour'            : hour,
        'is_weekend'               : is_weekend,
        'route_code'               : route_code,
        'customer_state_enc'       : cust_enc,
        'seller_state_enc'         : sel_enc,
    }])[features]

    predicted_days = float(model.predict(feature_vector)[0])
    predicted_days = max(1, round(predicted_days))

    arrival_date   = purchase_datetime + timedelta(days=predicted_days)
    lower          = max(1, predicted_days - 2)
    upper          = predicted_days + 2

    return {
        "predicted_delivery_days" : predicted_days,
        "estimated_arrival_date"  : arrival_date.strftime("%Y-%m-%d"),
        "confidence_range"        : f"{lower} - {upper} days",
        "distance_km"             : round(distance_km, 1),
        "seller_state"            : seller_state,
        "customer_state"          : customer_state,
    }