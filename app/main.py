from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from predict import predict_eta
from risk import assess_delay_risk
from database import save_eta_prediction, save_risk_alert

app = FastAPI(
    title="Logistics ETA Prediction API",
    description="Predicts delivery time for shipments based on order and location data.",
    version="1.0.0"
)


class OrderRequest(BaseModel):
    seller_state      : str
    customer_state    : str
    seller_zip        : int
    customer_zip      : int
    freight_value     : float
    product_weight_g  : float
    product_volume_cm3: float
    purchase_datetime : datetime
    seller_id         : Optional[str] = None

class RiskRequest(BaseModel):
    order_id                : str
    seller_state            : str
    customer_state          : str
    seller_zip              : int
    customer_zip            : int
    freight_value           : float
    product_weight_g        : float
    product_volume_cm3      : float
    purchase_datetime       : datetime
    estimated_delivery_date : datetime
    carrier_picked_up       : bool
    days_since_purchase     : int
    seller_id               : Optional[str] = None


@app.get("/")
def root():
    return {"message": "Logistics ETA API is running ✓"}

@app.get("/health")
def health():
    return {"status": "healthy", "model": "XGBoost ETA v4"}

@app.post("/predict-eta")
def predict(order: OrderRequest):
    try:
        result = predict_eta(
            seller_state       = order.seller_state,
            customer_state     = order.customer_state,
            seller_zip         = order.seller_zip,
            customer_zip       = order.customer_zip,
            freight_value      = order.freight_value,
            product_weight_g   = order.product_weight_g,
            product_volume_cm3 = order.product_volume_cm3,
            purchase_datetime  = order.purchase_datetime,
            seller_id          = order.seller_id
        )
        save_eta_prediction(result, order.model_dump())
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/delay-risk")
def delay_risk(order: RiskRequest):
    try:
        result = assess_delay_risk(
            order_id                = order.order_id,
            seller_state            = order.seller_state,
            customer_state          = order.customer_state,
            seller_zip              = order.seller_zip,
            customer_zip            = order.customer_zip,
            freight_value           = order.freight_value,
            product_weight_g        = order.product_weight_g,
            product_volume_cm3      = order.product_volume_cm3,
            purchase_datetime       = order.purchase_datetime,
            estimated_delivery_date = order.estimated_delivery_date,
            carrier_picked_up       = order.carrier_picked_up,
            days_since_purchase     = order.days_since_purchase,
            seller_id               = order.seller_id
        )
        save_risk_alert(result)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))