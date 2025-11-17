from datetime import datetime
from typing import Dict, Optional
import pandas as pd

from app.calculation_status.services.calculation_status import trigger_start_calculation, trigger_end_calculation
from app.database import db

COL_PC   = "patch_compliance_pct"
COL_MTTP = "mean_time_to_patch_days"
COL_TRAIN= "training_completion_rate_pct"
COL_AVAIL= "system_availability_pct"
COL_MTTC = "mean_time_to_contain_hours"
COL_MTTD = "mean_time_to_detect_mins"  
COL_INC  = "security_incidents_count"
COL_MTTR = "mean_time_to_resolve_days"
COL_PHISH= "phishing_simulation_click_rate_pct"

DEFAULT_WEIGHTS = {
    "prevent":   0.2,
    "prepare":   0.1,
    "continue":  0.2,
    "constrain": 0.2,
    "recover":   0.2,
    "understand":0.1,
}

def _safe_inverse_norm(series: pd.Series) -> pd.Series:
    """
    Inverse normalization for 'lower is better' metrics:
      Mi' = 1 - Mi / max(Mi)
    If max(Mi) == 0 (all zeros), define Mi' = 1 (best).
    """
    s = pd.to_numeric(series, errors="coerce").fillna(0)
    m = s.max()
    if pd.isna(m) or m == 0:
        return pd.Series(1.0, index=s.index)
    return 1 - (s / m)

def _direct_pct_norm(series: pd.Series) -> pd.Series:
    """
    Direct normalization for percentage metrics:
      Mi' = Mi / 100
    Clips to [0, 1] for safety.
    """
    s = pd.to_numeric(series, errors="coerce").fillna(0)
    s = s.clip(lower=0, upper=100)
    return s / 100.0

def recompute_and_upsert_security_score(user_id: str, weights: Optional[Dict[str, float]] = None) -> Dict:
    """
    Recompute monthly objective subscores and overall score from company_historical_metrics
    using the provided weights (or defaults). Upsert into `security_score`.
    If `weights` is provided, we persist it to `weights_used` .
    """
    
    weights = weights or DEFAULT_WEIGHTS

    proc = db.find_one({"user_id": user_id}, collection_name="company_historical_metrics")
    if not proc or not proc.get("data"):
        db.find_one_and_update(
            {"user_id": user_id},
            {
                "$set": {
                    "user_id": user_id,
                    "data": {},
                    "latest_data_updated_date": None,
                    "weights_used": weights,
                },
                "$setOnInsert": {
                    "weights_updated_date": datetime.utcnow(),
                },
            },
            collection_name="security_score",
            upsert=True,
        )
        return {"updated": False, "reason": "no_processed_metrics"}

    latest_ingestion = proc.get("latest_ingestion_date")

    rows = []
    for rec in proc["data"]:
        metrics = rec.get("metrics", {}) or {}
        rows.append({"metrics_date": rec.get("metrics_date")} | metrics)
    df = pd.DataFrame(rows)
    df = df.dropna(subset=["metrics_date"]).copy()
    df["metrics_date"] = df["metrics_date"].astype(str)

    pc_norm    = _direct_pct_norm(df.get(COL_PC))
    train_norm = _direct_pct_norm(df.get(COL_TRAIN))
    avail_norm = _direct_pct_norm(df.get(COL_AVAIL))
    phish_norm = _direct_pct_norm(df.get(COL_PHISH))

    mttp_inv   = _safe_inverse_norm(df.get(COL_MTTP))
    mttc_inv   = _safe_inverse_norm(df.get(COL_MTTC))
    mttd_inv   = _safe_inverse_norm(df.get(COL_MTTD))
    mttr_inv   = _safe_inverse_norm(df.get(COL_MTTR))
    inc_inv    = _safe_inverse_norm(df.get(COL_INC))

    df["Prevent"]    = 0.5 * pc_norm + 0.5 * mttp_inv
    df["Prepare"]    = train_norm
    df["Continue"]   = 0.5 * avail_norm + 0.5 * mttc_inv
    df["Constrain"]  = 0.5 * mttd_inv + 0.5 * inc_inv
    df["Recover"]    = mttr_inv
    df["Understand"] = 1 - phish_norm

    df["CyberPostureScore"] = (
        weights["prevent"]    * df["Prevent"]
      + weights["prepare"]    * df["Prepare"]
      + weights["continue"]   * df["Continue"]
      + weights["constrain"]  * df["Constrain"]
      + weights["recover"]    * df["Recover"]
      + weights["understand"] * df["Understand"]
    ) * 100.0

    scores_map = dict(zip(df["metrics_date"], df["CyberPostureScore"].round(2).astype(float)))

    update_doc = {
        "user_id": user_id,
        "data": scores_map,
        "latest_data_updated_date": latest_ingestion,
        "weights_used": weights,
    }

    db.find_one_and_update(
        {"user_id": user_id},
        {"$set": update_doc, "$setOnInsert": {"weights_updated_date": latest_ingestion or datetime.utcnow()}},
        collection_name="security_score",
        upsert=True,
    )
    
    return {
        "updated": True,
        "user_id": user_id,
        "latest_data_updated_date": latest_ingestion,
        "num_months": len(scores_map),
    }
