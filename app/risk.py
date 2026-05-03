from datetime import datetime
from predict import predict_eta

def assess_delay_risk(
    order_id: str,
    seller_state: str,
    customer_state: str,
    seller_zip: int,
    customer_zip: int,
    freight_value: float,
    product_weight_g: float,
    product_volume_cm3: float,
    purchase_datetime: datetime,
    estimated_delivery_date: datetime,
    carrier_picked_up: bool,
    days_since_purchase: int,
    seller_id: str = None
):
    eta = predict_eta(
        seller_state        = seller_state,
        customer_state      = customer_state,
        seller_zip          = seller_zip,
        customer_zip        = customer_zip,
        freight_value       = freight_value,
        product_weight_g    = product_weight_g,
        product_volume_cm3  = product_volume_cm3,
        purchase_datetime   = purchase_datetime,
        seller_id           = seller_id
    )

    predicted_total_days = eta['predicted_delivery_days']
    distance_km          = eta['distance_km']

    estimated_total_days = (estimated_delivery_date - purchase_datetime).days
    days_remaining       = estimated_total_days - days_since_purchase
    days_over_estimate   = predicted_total_days - estimated_total_days
    schedule_deviation   = days_since_purchase / max(estimated_total_days, 1)

    score = 0

    if days_over_estimate >= 5:
        score += 40
    elif days_over_estimate >= 3:
        score += 30
    elif days_over_estimate >= 1:
        score += 20
    elif days_over_estimate <= 0:
        score += 0

    if schedule_deviation > 0.85:
        score += 30
    elif schedule_deviation > 0.65:
        score += 20
    elif schedule_deviation > 0.45:
        score += 10

    if not carrier_picked_up:
        if days_since_purchase >= 3:
            score += 25
        elif days_since_purchase >= 2:
            score += 15
        else:
            score += 5

    if distance_km > 2000:
        score += 10
    elif distance_km > 1000:
        score += 5

    if days_remaining <= 1:
        score += 15
    elif days_remaining <= 3:
        score += 8

    score = min(score, 100)

    if score >= 66:
        risk_label = "HIGH"
        recommendation = "Contact customer proactively and review rerouting options."
    elif score >= 36:
        risk_label = "MEDIUM"
        recommendation = "Monitor closely. Consider sending customer a status update."
    else:
        risk_label = "LOW"
        recommendation = "Shipment is on track. No action required."

    reasons = []

    if not carrier_picked_up and days_since_purchase >= 2:
        reasons.append(f"carrier has not picked up after {days_since_purchase} days")

    if days_over_estimate > 0:
        reasons.append(f"model predicts {days_over_estimate} day(s) beyond original estimate")

    if days_remaining <= 3:
        reasons.append(f"only {days_remaining} day(s) remaining on delivery estimate")

    if distance_km > 2000:
        reasons.append(f"long distance route ({distance_km}km) increases variability")

    if not reasons:
        reasons.append("all signals are within normal range")

    risk_reason = (
        f"{seller_state} → {customer_state} shipment flagged: "
        + ", ".join(reasons) + "."
    ).capitalize()

    return {
        "order_id"                 : order_id,
        "risk_score"               : score,
        "risk_label"               : risk_label,
        "risk_reason"              : risk_reason,
        "recommendation"           : recommendation,
        "predicted_total_days"     : predicted_total_days,
        "estimated_total_days"     : estimated_total_days,
        "days_since_purchase"      : days_since_purchase,
        "days_remaining_on_estimate": max(days_remaining, 0),
        "carrier_picked_up"        : carrier_picked_up,
        "distance_km"              : distance_km,
    }