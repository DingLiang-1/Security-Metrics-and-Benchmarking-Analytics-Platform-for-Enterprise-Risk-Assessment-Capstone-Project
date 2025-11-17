from fastapi import APIRouter, HTTPException, Query, Body, Depends
from pydantic import BaseModel, Field
from datetime import datetime, timezone
from typing import Dict
import pandas as pd

from app.database import db
from app.security_score.services.security_score_updater import recompute_and_upsert_security_score
from app.auth.middleware import get_current_user 

router = APIRouter(prefix="/security-score", tags=["security-score"])

DEFAULT_WEIGHTS = {
    "prevent": 0.2,
    "prepare": 0.1,
    "continue": 0.2,
    "constrain": 0.2,
    "recover": 0.2,
    "understand": 0.1,
}

def _now_iso_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")

def _sum_to_one(weights: Dict[str, float], tol: float = 1e-6) -> bool:
    total = sum(float(weights.get(k, 0.0)) for k in ["prevent", "prepare", "continue", "constrain", "recover", "understand"])
    return abs(total - 1.0) < tol

def _safe_inverse_norm(series: pd.Series) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce").fillna(0)
    m = s.max()
    if pd.isna(m) or m == 0:
        return pd.Series(1.0, index=s.index)
    return 1 - (s / m)

def _direct_pct_norm(series: pd.Series) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce").fillna(0).clip(0, 100)
    return s / 100.0

@router.get("/health")
async def health():
    return {"ok": True}

@router.get("/for-user")
async def get_security_score_for_user(
    current_user = Depends(get_current_user), 
):
    user_id = current_user["user_id"]
    doc = db.find_one({"user_id": user_id}, collection_name="security_score")
    if not doc:
        raise HTTPException(status_code=404, detail="security_score not found for user")

    doc.setdefault("weights_used", DEFAULT_WEIGHTS.copy())
    doc.setdefault("weights_updated_date", None)
    doc.pop("_id", None)
    return doc

@router.get("/latest")
async def get_latest_security_score(
    current_user = Depends(get_current_user),  
):
    user_id = current_user["user_id"]
    doc = db.find_one({"user_id": user_id}, collection_name="security_score")
    if not doc or not doc.get("data"):
        raise HTTPException(status_code=404, detail="no scores for user")

    data = doc["data"]
    months = sorted([m for m in data.keys() if m])
    latest = months[-1]

    payload = {
        "user_id": user_id,
        "latest_month": latest,
        "score": float(data[latest]),
        "latest_data_updated_date": doc.get("latest_data_updated_date"),
    }
    if "weights_used" in doc:
        payload["weights_used"] = doc["weights_used"]
    if "weights_updated_date" in doc:
        payload["weights_updated_date"] = doc["weights_updated_date"]
    return payload

class WeightsPayload(BaseModel):
    prevent:    float = Field(..., ge=0, le=1, description="Wprevent")
    prepare:    float = Field(..., ge=0, le=1, description="Wprepare")
    continue_:  float = Field(..., ge=0, le=1, alias="continue", description="Wcontinue")
    constrain:  float = Field(..., ge=0, le=1, description="Wconstrain")
    recover:    float = Field(..., ge=0, le=1, description="Wrecover")
    understand: float = Field(..., ge=0, le=1, description="Wunderstand")

    class Config:
        allow_population_by_field_name = True

@router.put("/weights")
async def update_weights(
    weights: WeightsPayload = Body(..., embed=True),
    current_user = Depends(get_current_user),  
):
    user_id = current_user["user_id"]
    w = {
        "prevent":    float(weights.prevent),
        "prepare":    float(weights.prepare),
        "continue":   float(weights.continue_),
        "constrain":  float(weights.constrain),
        "recover":    float(weights.recover),
        "understand": float(weights.understand),
    }
    if not _sum_to_one(w):
        raise HTTPException(status_code=422, detail="Weights must sum to 1.0")

    now = _now_iso_utc()

    db.find_one_and_update(
        {"user_id": user_id},
        {
            "$set": {
                "user_id": user_id,
                "weights_used": w,
                "weights_updated_date": now,
                "data": {},  # keep: force recompute below
            },
            "$setOnInsert": {
                "latest_data_updated_date": None,
            },
        },
        collection_name="security_score",
        upsert=True,
    )

    # recompute with new weights (dataset-relative normalization)
    recompute_result = recompute_and_upsert_security_score(user_id=user_id, weights=w)

    doc = db.find_one({"user_id": user_id}, collection_name="security_score")
    if not doc:
        raise HTTPException(status_code=500, detail="Failed to read back updated document after recompute")

    doc.pop("_id", None)
    return {"doc": doc, "recompute": recompute_result}

@router.get("/breakdown")
async def get_security_score_breakdown(
    current_user = Depends(get_current_user), 
):
    user_id = current_user["user_id"]
    proc = db.find_one({"user_id": user_id}, collection_name="company_historical_metrics")
    if not proc or not proc.get("data"):
        raise HTTPException(status_code=404, detail="no company_historical_metrics for user")

    rows = []
    for rec in proc["data"]:
        metrics = rec.get("metrics", {}) or {}
        rows.append({"metrics_date": rec.get("metrics_date")} | metrics)
    df = pd.DataFrame(rows).dropna(subset=["metrics_date"]).copy()
    if df.empty:
        raise HTTPException(status_code=404, detail="no data rows")

    COL_PC    = "patch_compliance_pct"
    COL_MTTP  = "mean_time_to_patch_days"
    COL_TRAIN = "training_completion_rate_pct"
    COL_AVAIL = "system_availability_pct"
    COL_MTTC  = "mean_time_to_contain_hours"
    COL_MTTD  = "mean_time_to_detect_mins"
    COL_INC   = "security_incidents_count"
    COL_MTTR  = "mean_time_to_resolve_days"
    COL_PHISH = "phishing_simulation_click_rate_pct"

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
    df["Continue_"]  = 0.5 * avail_norm + 0.5 * mttc_inv
    df["Constrain"]  = 0.5 * mttd_inv + 0.5 * inc_inv
    df["Recover"]    = mttr_inv
    df["Understand"] = 1 - phish_norm

    df = df.sort_values("metrics_date")
    latest = df.iloc[-1]

    ss_doc = db.find_one({"user_id": user_id}, collection_name="security_score") or {}
    weights_used = ss_doc.get("weights_used") or DEFAULT_WEIGHTS
    w = {
        "prevent":    float(weights_used.get("prevent",    DEFAULT_WEIGHTS["prevent"])),
        "prepare":    float(weights_used.get("prepare",    DEFAULT_WEIGHTS["prepare"])),
        "continue_":  float(weights_used.get("continue",   DEFAULT_WEIGHTS["continue"])),
        "constrain":  float(weights_used.get("constrain",  DEFAULT_WEIGHTS["constrain"])),
        "recover":    float(weights_used.get("recover",    DEFAULT_WEIGHTS["recover"])),
        "understand": float(weights_used.get("understand", DEFAULT_WEIGHTS["understand"])),
    }

    prevent_score     = float(round(latest["Prevent"]    * 100, 2))
    prepare_score     = float(round(latest["Prepare"]    * 100, 2))
    continue_score    = float(round(latest["Continue_"]  * 100, 2))
    constrain_score   = float(round(latest["Constrain"]  * 100, 2))
    recover_score     = float(round(latest["Recover"]    * 100, 2))
    understand_score  = float(round(latest["Understand"] * 100, 2))

    overall = (
        w["prevent"]    * latest["Prevent"] +
        w["prepare"]    * latest["Prepare"] +
        w["continue_"]  * latest["Continue_"] +
        w["constrain"]  * latest["Constrain"] +
        w["recover"]    * latest["Recover"] +
        w["understand"] * latest["Understand"]
    ) * 100.0

    return {
        "user_id": user_id,
        "latest_month": latest["metrics_date"],
        "components": {
            "prevent":    prevent_score,
            "prepare":    prepare_score,
            "continue":   continue_score,
            "constrain":  constrain_score,
            "recover":    recover_score,
            "understand": understand_score,
        },
        "overall": float(round(overall, 2)),
        "weights_used": weights_used,
        "weights_updated_date": ss_doc.get("weights_updated_date"),
    }
