from datetime import datetime, timezone, timedelta
import pandas as pd
from app.database import db

SGT = timezone(timedelta(hours=8))  # Singapore time zone


#-- Handles consolidation and processing of company & industry metrics
# 1. Update_company_historical_metrics(): maintains each company's cleaned historical metrics -> MongoDB's `company_historical_metrics` collection 
# 2. Update_industry_historical_metrics(): recomputes monthly industry averages across all companies whenever a new company uploads metrics data -> MongoDB's `industry_historical_metrics` collection


#-- 1. Update per-company historical metrics upon successful file upload
# Each doc: metric values for that user_id, for that metrics_date
def prepare_company_historical_metrics(df, ingestion_date: str, overwrite: bool, user_id: str):
    # Query current company's record of processed historical metrics
    processed_doc = db.find_one({"user_id": user_id}, collection_name="company_historical_metrics")

    # Looping through each record in newly uploaded file
    # Save in database with each object containing:
        # metrics_date: YYYY-MM
        # data_taken_from_datetime: datetime of file where the metric row is taken from
        # metrics: dictionary of metrics and associated values
    new_records = []
    for _, row in df.iterrows():
        ym = pd.to_datetime(row["date"], errors="coerce").strftime("%Y-%m")
        metrics_dict = {col: row.get(col, None) for col in df.columns if col != "date"}
        new_records.append({
            "metrics_date": ym,
            "data_taken_from_datetime": ingestion_date,
            "metrics": metrics_dict,
        })

    # Case 1: No existing document in database: create new doc based on new file upload
    if not processed_doc:
        processed_doc = {
            "user_id": user_id,
            "latest_ingestion_date": ingestion_date,
            "data": new_records,
        }

    # Case 2: Update existing document
    # Loop through all records to see if there is a matching metrics_date
    # If there exists matching metrics_date 
        # User wants to overwrite that metrics_date values: proceed to overwrite
        # Else: retain that exising record and not do anything about it, don't update ingestion_date
    # If there isn't matching metrics_date
        # Just append that metrics_date document into the collection
    else:
        existing = processed_doc.get("data", [])
        for new_r in new_records:
            old = next((r for r in existing if r["metrics_date"] == new_r["metrics_date"]), None)
            if old:
                if overwrite:
                    idx = existing.index(old)
                    existing[idx] = new_r
            else:
                existing.append(new_r)
        processed_doc["latest_ingestion_date"] = ingestion_date

    processed_doc["data"] = sorted(
        processed_doc["data"], key=lambda r: r["metrics_date"]
    )

    print("[CompanyMetrics] Successfully processed historical metrics.")
    return processed_doc



#-- 2. Recompute industry average upon each company's successful file upload
# Each doc: average metric values for that metric for that metrics_date
def prepare_industry_historical_metrics(user_id, company_hist_doc):

    #-- a. Obtain metric values from all companies
    company_docs = db.find({}, "company_historical_metrics")

    # Replace this user's old record with the new in-memory one, company_hist_doc
    company_docs = [doc for doc in company_docs if doc.get("user_id") != user_id]
    company_docs.append(company_hist_doc)

    # Flatten all companies' metrics into a long-form dataframe
    rows = []
    for doc in company_docs:
        user = doc.get("user_id")
        for entry in doc.get("data", []):
            date = entry.get("metrics_date")
            metrics = entry.get("metrics", {})
            if metrics:
                row = {"Company": user, "Date": date}
                row.update(metrics)
                rows.append(row)

    if not rows:
        print("[IndustryMetrics] No valid metric rows found.")
        return


    #-- Obtain full set of metrics_date
    df = pd.DataFrame(rows)
    df["Date"] = pd.to_datetime(df["Date"], format="%Y-%m", errors="coerce")
    df = df.dropna(subset=["Date"])

    # Compute industry average for each metric per month
    numeric_cols = [c for c in df.columns if c not in ["Company", "Date"]]
    industry_df = (
        df.groupby("Date")[numeric_cols]
        .agg(["mean", "count", "sum"])  # mean = avg value, count = number of companies contributing
        .sort_index()
    )

    # Flatten MultiIndex columns (e.g., mean_time_to_patch_days → mean_time_to_patch_days_mean)
    industry_df.columns = [f"{col[0]}_{col[1]}" for col in industry_df.columns]

    payloads = {}
    # Store each metric as its own document
    for metric in numeric_cols:
        mean_col = f"{metric}_mean"
        count_col = f"{metric}_count"
        sum_col = f"{metric}_sum"

        metric_records = []
        for date, row in industry_df.iterrows():
            metric_records.append({
                "metrics_date": date.strftime("%Y-%m"),
                "industry_avg_value": float(row[mean_col]) if pd.notna(row[mean_col]) else None,
                "num_companies": int(row[count_col]) if pd.notna(row[count_col]) else 0,
                "industry_sum_value": float(row[sum_col]) if pd.notna(row[sum_col]) else None,
            })

        payloads[metric] = {
            "metric_key": metric,
            "metric_label": metric.replace("_", " ").title(),
            "data": metric_records,
            "last_updated_at": datetime.now(SGT).isoformat(),
        }

    print("[IndustryMetrics] Successfully processed industry averages.")
    return payloads