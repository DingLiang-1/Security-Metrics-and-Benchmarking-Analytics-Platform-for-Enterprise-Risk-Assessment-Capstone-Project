import pandas as pd
from datetime import datetime
from app.database import db
from .constants import METRIC_INFO
import numpy as np

#-- 1. For metric comparison graph
# Combines company historical data, company forecasts,
# industry historical averages, and industry forecasts

def get_compare_payload(user_id: str, metric_key: str):
    metric_label = METRIC_INFO.get(metric_key, {}).get("label", metric_key)

    # --- Company Historical ---
    company_doc = db.find_one({"user_id": user_id}, "company_historical_metrics")
    company_hist = []
    if company_doc and company_doc.get("data"):
        for entry in company_doc["data"]:
            val = entry.get("metrics", {}).get(metric_key)
            if val is not None:
                company_hist.append({
                    "Date": entry["metrics_date"],
                    "Value": float(val)
                })

    # --- Company Forecast ---
    company_forecast_doc = db.find_one({"user_id": user_id, "metric_key": metric_key}, "company_metrics_forecasts")
    company_forecast = []
    if company_forecast_doc:
        for f in company_forecast_doc.get("forecast_data", []):
            company_forecast.append({
                "Date": f["metrics_date"],
                "Forecast": float(f.get("forecast", 0)),
                "Lower": float(f.get("lower", 0)),
                "Upper": float(f.get("upper", 0)),
            })

    # --- Industry Historical ---
    industry_doc = db.find_one({"metric_key": metric_key}, "industry_historical_metrics")
    industry_hist = []
    if industry_doc and industry_doc.get("data"):
        for entry in industry_doc["data"]:
            val = entry.get("industry_avg_value")
            if val is not None:
                industry_hist.append({
                    "Date": entry["metrics_date"],
                    "Value": float(val)
                })

    # --- Industry Forecast ---
    industry_forecast_doc = db.find_one({"metric_key": metric_key}, "industry_metrics_forecasts")
    industry_forecast = []
    if industry_forecast_doc:
        for f in industry_forecast_doc.get("forecast_data", []):
            industry_forecast.append({
                "Date": f["metrics_date"],
                "Forecast": float(f.get("forecast", 0))
            })

    payload = {
        "metric_key": metric_key,
        "metric_label": metric_label,
        "series": {
            "company_historical": company_hist,
            "industry_historical": industry_hist,
            "company_forecast": company_forecast,
            "industry_forecast": industry_forecast,
        },
    }
    
    print(f"[MetricCalculator] Compare payload ready for {metric_key}")
    return payload




#-- 2. For peer comparison table
# Compares latest company metrics vs industry average

def get_peer_table(user_id: str):
    # -- Get company historical data
    company_doc = db.find_one({"user_id": user_id}, "company_historical_metrics")
    if not company_doc or not company_doc.get("data"):
        return {"user_id": user_id, "peers": []}

    # Determine latest month with company data (determines the month displayed in the table)
    all_dates = [entry.get("metrics_date") for entry in company_doc["data"] if entry.get("metrics_date")]
    if not all_dates:
        return {"user_id": user_id, "peers": []}
    latest_date = max(all_dates)

     # Extract company's metrics for latest month
    latest_entry = next((e for e in company_doc["data"] if e.get("metrics_date") == latest_date), None)
    if not latest_entry:
        return {"user_id": user_id, "peers": []}
    company_metrics = latest_entry.get("metrics", {})

    #-- Prepare rows for peer comparison
    peer_rows = []
    for metric_key, company_value in company_metrics.items():
        if company_value is None:
            continue

        # Retrieve industry average for same metric and month
        industry_doc = db.find_one({"metric_key": metric_key}, "industry_historical_metrics")
        industry_avg = None
        if industry_doc and industry_doc.get("data"):
            match = next(
                (d for d in industry_doc["data"] 
                 if d.get("metrics_date") == latest_date and d.get("num_companies", 0) > 1),
                None
            )
            if match:
                industry_avg = match.get("industry_avg_value")

        # Determine relative performance status
        if industry_avg is None:
            status = "no_industry"
        elif company_value > industry_avg:
            status = "above"
        elif company_value < industry_avg:
            status = "below"
        else:
            status = "neutral"

        peer_rows.append({
            "metric_key": metric_key,
            "metric_label": METRIC_INFO.get(metric_key, {}).get("label", metric_key),
            "company_value": float(company_value),
            "industry_avg": float(industry_avg) if industry_avg is not None else None,
            "status": status,
            "metrics_date": latest_date,
        })

    payload = {
        "user_id": user_id,
        "latest_month": latest_date,
        "peers": peer_rows,
    }

    print(f"[MetricCalculator] Generated peer comparison table for {user_id} ({latest_date})")
    return payload