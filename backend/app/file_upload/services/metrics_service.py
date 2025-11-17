from datetime import datetime
import pandas as pd
from fastapi import HTTPException
from fastapi.responses import JSONResponse
import json
from fastapi.encoders import jsonable_encoder
from fastapi import BackgroundTasks

from app.database import db
from app.file_upload.utils import ingest_core
from app.file_upload.schemas import REQUIRED_COLUMNS, METRICS_SCHEMA
from app.file_upload.constants import (
    METRICS_VALUES_ERRORS,
    METRICS_LOGIC_ERRORS,
    METRICS_LOGIC_WARNINGS,
    METRICS_TEMPORAL_ERRORS,
    METRICS_OVERWRITE_RESPONSES,
    METRICS_FORECAST_WARNINGS
)
from app.metric_calculator.constants import MIN_DATA_FOR_SARIMA
from datetime import datetime, timedelta, timezone
from app.security_score.services.security_score_updater import recompute_and_upsert_security_score
from app.metric_calculator.metric_commit_service import process_and_commit_metrics_job


SGT = timezone(timedelta(hours=8))  # Singapore time zone

#---- Main metrics dataset upload pipeline: ----
# 1. Read + generic validation on uploaded file
# 2. Filter + align to schema-defined columns
# 3. Run dataset-specific validation
# 4. Store data in 'metrics' collection (raw uploads)
# 5. Store data in 'company_historical_metrics' collection (consolidated metrics data)
async def upload_metrics(file, overwrite: bool, confirm: bool, user_id: str, background_tasks: BackgroundTasks):
    # Ingest Data + Basic Generic Validation
    payload = await ingest_core(file=file, category="metrics", required_columns=REQUIRED_COLUMNS["metrics"])
    df = payload["dataframe"]

    # Filter only data in required cols + align to schema-defined cols
    df = df[[col for col in REQUIRED_COLUMNS["metrics"] if col in df.columns]]

    # -- Data Validation
    df = schema_and_range_error_check(df)
    df, warnings = validate_metrics_integrity(df, user_id)

    overlap_info = check_existing_months_in_db(df, user_id)
    overlapping_months = overlap_info["overlapping_months"]
    
    if overlap_info.get("forecast_data_warning"):
        warnings.append(overlap_info["forecast_data_warning"])

    # If warnings exist and user has not confirmed yet 
    if warnings and not confirm:
        return JSONResponse(
            status_code=200,
            content=jsonable_encoder({
                "status": "pending_confirmation",
                "message": (
                    "File validation passed, but non-blocking warnings were detected. "
                    "Please review them and confirm upload to proceed."
                ),
                "filename": payload["filename"],
                "warnings": warnings,
                "confirm_required": True,
            }),
        )
    
    # Return structured JSON response instead of raising exception
    if overlapping_months and not overwrite:
        return JSONResponse(
            status_code=409,
            content=jsonable_encoder({
                "status": "conflict",
                "code": "DATA_OVERWRITE_CONFIRMATION_REQUIRED",
                "message": METRICS_OVERWRITE_RESPONSES["CONFLICT_MESSAGE"].format(months=overlapping_months),
                "filename": payload["filename"],
                "existing_months": overlapping_months,
                "existing_values": overlap_info["existing_values"],
                "new_values": overlap_info["new_values"]
            }),
        )

    ingestion_date = datetime.now(SGT).isoformat()

    # Insert document to 'metrics' collection (raw uploads)
    doc = {
        "user_id": user_id,  
        "ingestion_date": ingestion_date,
        "filename": payload["filename"],
        "columns": REQUIRED_COLUMNS["metrics"],
        "data": df.to_dict(orient="records"),
        "metrics_dates_available": sorted(
            [d.strftime("%Y-%m") if hasattr(d, "strftime") else str(d)
            for d in df["date"].dropna().unique().tolist()]
        ),
    }

    db.insert_one(doc, collection_name="metrics")

    #--  Executing tasks
    # Update metrics-related databases (apart from metrics)
    # Forecasts
    # Security Posture Score
    background_tasks.add_task(
        process_and_commit_metrics_job,
        df,
        ingestion_date,
        overwrite,
        user_id,
    )

    if overwrite:
        return JSONResponse(
            status_code=200,
            content=jsonable_encoder({
                "success": True,
                "status": "overwrite_success",
                "message": f"Data for {len(overlap_info['overlapping_months'])} month(s) "
                    f"({', '.join(overlap_info['overlapping_months'])}) have been overwritten successfully.",
                "filename": payload["filename"],
                "overwritten_months": overlap_info["overlapping_months"],  
                "metrics_dates_available": sorted(
                    [d.strftime("%Y-%m") if hasattr(d, "strftime") else str(d)
                    for d in df["date"].dropna().unique().tolist()]
                ),
                "warnings": warnings,
            })
        )
    
    # Include non-blocking warnings in response
    return JSONResponse(
        status_code=200,
        content={
            "success": True,
            "status": "upload_success",
            "filename": payload["filename"],
            "metrics_dates_available": doc["metrics_dates_available"],
            "warnings": warnings,
        }
    )

#---- Metrics Dataset - Specific Data Validation Helper Functions ----
#-- 1. Checking data type and range of cols (strict error check)
def schema_and_range_error_check(df):
    df = df.copy()

    invalid_date_cols = []
    non_numeric_cols = []
    non_integer_cols = []
    range_violations = []

    for col, meta in METRICS_SCHEMA.items():
        expected_type = meta["type"] 
        value_range = meta["range"]

        #-- 1. Convert according to type
        if expected_type == "date":
            raw_dates = df[col].astype(str).str.strip()
            year_only_mask = raw_dates.str.match(r"^\d{4}$", na=False) # Identify entries with only a 4-digit year (missing month information)
            df[col] = pd.to_datetime(raw_dates, errors="coerce")
            # Mark invalids: unparseable OR year-only values
            invalid_mask = df[col].isna() | year_only_mask
            if invalid_mask.any():
                invalid_date_cols.append(col)
            # Standardise valid entries
            df.loc[~invalid_mask, col] = df.loc[~invalid_mask, col].dt.strftime("%Y-%m")

        elif expected_type in {"float", "int"}:
            # Clean raw strings (strip units / symbols if any)
            units_to_remove = [
                "%", "days", "day", "d", "hours", "hour", "hrs", "hr", "h",
                "mins", "min", "minutes", "minute"
            ]
            df[col] = df[col].astype(str)
            for unit in units_to_remove:
                df[col] = df[col].str.replace(unit, "", regex=False)
            df[col] = df[col].str.strip()

            # Convert to numeric
            df[col] = pd.to_numeric(df[col], errors="coerce")
            # Detect invalid conversions
            if df[col].isna().any():
                non_numeric_cols.append(col)
            # Integer enforcement
            if expected_type == "int":
                if (df[col] % 1 != 0).any():
                    non_integer_cols.append(col)
                df[col] = df[col].astype("Int64")
        
        else: 
            # The remaining data types should be string
            df[col] = df[col].astype(str).fillna("") # should not have NA values


        #-- 2. Range validation
        if value_range:
            lower_bound, upper_bound = value_range
            lower_viol = (lower_bound is not None) and (df[col] < lower_bound).any()
            upper_viol = (upper_bound is not None) and (df[col] > upper_bound).any()
            if lower_viol or upper_viol:
                range_violations.append(col)
        
    #-- Aggregate all errors
    errors = []
    range_msgs = []
    if invalid_date_cols:
        errors.append(METRICS_VALUES_ERRORS["INVALID_DATE_FORMAT"].format(cols=invalid_date_cols))
    if non_numeric_cols:
        errors.append(METRICS_VALUES_ERRORS["NON_NUMERIC_VALUES"].format(cols=non_numeric_cols))
    if non_integer_cols:
        errors.append(METRICS_VALUES_ERRORS["NON_INTEGER_VALUES"].format(cols=non_integer_cols))

    if range_violations: 
        for col in range_violations:
            lower_bound, upper_bound = METRICS_SCHEMA[col]["range"]
            # Construct inequality-style range string 
            if lower_bound is not None and upper_bound is not None:
                range_text = f"{lower_bound} ≤ value ≤ {upper_bound}"
            elif lower_bound is not None and upper_bound is None:
                range_text = f"value ≥ {lower_bound}"
            elif lower_bound is None and upper_bound is not None:
                range_text = f"value ≤ {upper_bound}"
            else:
                range_text = "no range"
            range_msgs.append(
                METRICS_VALUES_ERRORS["OUT_OF_RANGE"].format(col=col, range_text=range_text)
            )
        errors.append(METRICS_VALUES_ERRORS["RANGE_VIOLATION_SUMMARY"]) # Overall error message for range violation
    errors.extend(range_msgs)

    #-- Raise if any errors
    if errors:
        raise HTTPException(
            status_code=422,
            detail={"code": "METRICS_VALIDATION_ERROR",
                    "message": METRICS_VALUES_ERRORS["VALIDATION_FAILED"],
                    "errors": errors,
                    "warnings": []},
        )

    #-- Return clean df
    df = df[[col for col in METRICS_SCHEMA.keys() if col in df.columns]]
    return df




def validate_metrics_integrity(df: pd.DataFrame, user_id: str):
    """
    Performs Round 4: Full integrity validation for metrics dataset.
    Combines all strict error checks (cross-metric logic + temporal consistency)
    into a single aggregated error response, and collects soft warnings.

    Returns:
        (clean_df, warnings) if all strict checks pass.
    Raises:
        HTTPException(422) with all strict validation errors combined.
    """
    errors = []
    warnings = []
    
    # -- Cross-Metric Soft Warnings (non-blocking)
    try:
        warnings.extend(flag_cross_metric_logic_warnings(df))
    except Exception:
        # warnings should never break upload
        pass

    # -- Cross-Metric Logical Strict Checks
    try:
        cross_metrics_logic_error_check(df)
    except HTTPException as e:
        if e.status_code == 422 and "errors" in e.detail:
            errors.extend(e.detail["errors"])
        else:
            raise e  # unexpected error — bubble up

    # -- Temporal Consistency Strict Checks
    try:
        temporal_consistency_error_check(df, user_id)
    except HTTPException as e:
        # append the human-readable message from temporal errors
        if e.status_code == 422 and "message" in e.detail:
            errors.append(e.detail["message"])
        else:
            raise e

    # -- Raise single consolidated 422 error if any strict errors found
    if errors:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "METRICS_INTEGRITY_VALIDATION_FAILED",
                "message": (
                    "Strict integrity validation failed for the uploaded metrics dataset. "
                    "Please review and fix all listed issues before re-uploading."
                ),
                "errors": errors,
                "warnings": warnings or [],
            },
        )

    # Return df + soft warnings (if any)
    return df, warnings




#-- 2. Cross-Metrics Logical Validation Helper 
# Checking for metric values that are strictly wrong
def cross_metrics_logic_error_check(df: pd.DataFrame):
    cross_logic_errors = []

    #-- 1. MTTP > 0 when Patch Compliance = 0%
    if ("mean_time_to_patch_days" in df.columns and "patch_compliance_pct" in df.columns):
        invalid_patch = (df["mean_time_to_patch_days"] > 0) & (df["patch_compliance_pct"] == 0)
        if invalid_patch.any():
            cross_logic_errors.append(METRICS_LOGIC_ERRORS["PATCH_COMPLIANCE_CONFLICT"])


    #-- 2. MTTD = 0 with Incidents > 0
    if "security_incidents_count" in df.columns:
        if "mean_time_to_detect_mins" in df.columns:
            invalid_detect = (df["mean_time_to_detect_mins"] == 0) & (df["security_incidents_count"] > 0)
            if invalid_detect.any():
                cross_logic_errors.append(METRICS_LOGIC_ERRORS["ZERO_TIME_WITH_INCIDENTS"]["DETECT"])

    #-- 3. Security Incidents Count = 0 while MTTD > 0
    if "security_incidents_count" in df.columns:
        if "mean_time_to_detect_mins" in df.columns:
            invalid_detect = (df["security_incidents_count"] == 0) & (df["mean_time_to_detect_mins"] > 0)
            if invalid_detect.any():
                cross_logic_errors.append(METRICS_LOGIC_ERRORS["INCIDENT_ZERO_WITH_TIMES"]["DETECT"])

    #-- Raise if any contradictions found
    if cross_logic_errors:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "METRICS_LOGIC_CONFLICT",
                "message": METRICS_LOGIC_ERRORS["SUMMARY"],
                "errors": cross_logic_errors,
            },
        )


#---- 3. Cross-Metrics Logical Soft Warnings Helper ----
# Anomalies that may not invalidate the dataset, but are worth user review before upload.
def flag_cross_metric_logic_warnings(df: pd.DataFrame):
    warnings = []

    #-- 1. High System Availability but Many Incidents
    if ("system_availability_pct" in df.columns and "security_incidents_count" in df.columns):
        inconsistent_avail = (
            (df["system_availability_pct"] > 99.9) & (df["security_incidents_count"] > 5)
        )
        if inconsistent_avail.any():
            warnings.append(METRICS_LOGIC_WARNINGS["HIGH_AVAIL_MANY_INCIDENTS"])

    #-- 2. Sharp availability fluctuation (>5%)
    if "system_availability_pct" in df.columns and "date" in df.columns:
        try:
            df_sorted = df.sort_values(by="date")
            df_sorted["availability_change"] = df_sorted["system_availability_pct"].pct_change() * 100
            large_avail_change = df_sorted["availability_change"].abs() > 5
            if large_avail_change.any():
                warnings.append(METRICS_LOGIC_WARNINGS["AVAIL_FLUCTUATION"])
        except Exception:
            pass
    
    #-- 3. MTTR/MTTC = 0 with Incidents > 0
    # if "security_incidents_count" in df.columns:
    #     if "mean_time_to_contain_hours" in df.columns:
    #             invalid_contain = (df["mean_time_to_contain_hours"] == 0) & (df["security_incidents_count"] > 0)
    #             if invalid_contain.any():
    #                 warnings.append(METRICS_LOGIC_WARNINGS["ZERO_TIME_WITH_INCIDENTS"]["CONTAIN"])

    #     if "mean_time_to_resolve_days" in df.columns:
    #         invalid_resolve = (df["mean_time_to_resolve_days"] == 0) & (df["security_incidents_count"] > 0)
    #         if invalid_resolve.any():
    #             warnings.append(METRICS_LOGIC_WARNINGS["ZERO_TIME_WITH_INCIDENTS"]["RESOLVE"])

    #-- 4. Security Incident Counts = 0 when MTTR/MTTC > 0
    # if "security_incidents_count" in df.columns:
    #     if "mean_time_to_contain_hours" in df.columns:
    #         invalid_contain = (df["security_incidents_count"] == 0) & (df["mean_time_to_contain_hours"] > 0)
    #         if invalid_contain.any():
    #             warnings.append(METRICS_LOGIC_WARNINGS["INCIDENT_ZERO_WITH_TIMES"]["CONTAIN"])

    #     if "mean_time_to_resolve_days" in df.columns:
    #         invalid_resolve = (df["security_incidents_count"] == 0) & (df["mean_time_to_resolve_days"] > 0)
    #         if invalid_resolve.any():
    #             warnings.append(METRICS_LOGIC_WARNINGS["INCIDENT_ZERO_WITH_TIMES"]["RESOLVE"])
    return warnings



#---- 4. Temporal Consistency Error Checks Helper
# Strict validation for temporal consistency in the uploaded metrics dataset.
# Ensures:
#     1. No duplicate YYYY-MM values within the upload.
#     2. No missing (gapped) months within the upload.
#     3. No missing months relative to existing database records.
# Raises HTTPException(422) if any violation occurs.
def temporal_consistency_error_check(df: pd.DataFrame, user_id: str):
    # Convert to datetime for comparison
    df_dates = pd.to_datetime(df["date"], format="%Y-%m", errors="coerce").dropna().sort_values()

    #-- 1. Duplicate YYYY-MM values (metric date) within the upload
    duplicates = df["date"].duplicated(keep=False)
    if duplicates.any():
        dup_months = df.loc[duplicates, "date"].unique().tolist()
        raise HTTPException(
            status_code=422,
            detail={"code": "DUPLICATE_MONTHS",
                "message": METRICS_TEMPORAL_ERRORS["DUPLICATE_MONTHS"].format(months=dup_months),
            },
        )

    #-- 2. Missing months (gaps) within uploaded file
    full_range = pd.date_range(start=df_dates.min(), end=df_dates.max(), freq="MS")
    expected_months = pd.date_range(start=df_dates.min(), end=df_dates.max(), freq="MS").strftime("%Y-%m").tolist()
    uploaded_months = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m").dropna().unique().tolist()

    missing_months = sorted(set(expected_months) - set(uploaded_months))
    if missing_months:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "MISSING_MONTHS_WITHIN_FILE",
                "message": METRICS_TEMPORAL_ERRORS["MISSING_MONTHS_WITHIN_FILE"].format(months=missing_months),
            },
        )

    #-- 3. Missing months relative to DB (continuity with existing records)
    processed_doc = db.find_one({"user_id": user_id}, collection_name="company_historical_metrics")
    if processed_doc and processed_doc.get("data"):
        existing_dates = sorted(
            [rec["metrics_date"] for rec in processed_doc["data"] if "metrics_date" in rec]
        )
        if existing_dates:
            existing_dates = sorted(
                [rec["metrics_date"] for rec in processed_doc["data"] if "metrics_date" in rec]
            )

            latest_existing = max(existing_dates)
            latest_existing_dt = pd.to_datetime(latest_existing, format="%Y-%m")
            first_new_dt = df_dates.min()

            # Compute gap in months
            month_diff = (first_new_dt.year - latest_existing_dt.year) * 12 + (first_new_dt.month - latest_existing_dt.month)
            if month_diff > 1:
                raise HTTPException(
                    status_code=422,
                    detail={
                        "code": "GAP_FROM_EXISTING_DATA",
                        "message": METRICS_TEMPORAL_ERRORS["GAP_FROM_EXISTING_DATA"].format(
                            gap=month_diff - 1, latest=latest_existing, first=first_new_dt.strftime("%Y-%m")
                        ),
                    },
                )




#---- 5. Data Overwrite Helper
#-- Check which months in the uploaded dataset already exist in the company_historical_metrics collection.
# Returns:
#     {
#         "overlapping_months": [list of YYYY-MM],
#         "existing_values": {month: {...metrics...}},
#         "new_values": {month: {...metrics...}}
#     }
def check_existing_months_in_db(df: pd.DataFrame, user_id: str):
    processed_doc = db.find_one({"user_id": user_id}, collection_name="company_historical_metrics")  
    if not processed_doc or not processed_doc.get("data"):
        total_months = len(df["date"].unique())
        return {"overlapping_months": [], 
                "existing_values": {}, 
                "new_values": {},
                "total_months": total_months, 
                "forecast_data_warning": METRICS_FORECAST_WARNINGS["INSUFFICIENT_HISTORY"].format(total_months=total_months) if total_months < MIN_DATA_FOR_SARIMA else ""}

    existing_data = processed_doc["data"]
    df_existing = pd.DataFrame([{"date": rec["metrics_date"], **rec["metrics"]} for rec in existing_data])

    df_existing["date"] = pd.to_datetime(df_existing["date"], errors="coerce").dt.strftime("%Y-%m")
    df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m")

    # Merge to find overlapping months between uploaded file and DB
    merged = pd.merge(df, df_existing, on="date", how="inner", suffixes=("_new", "_old"))

    existing_months = set(df_existing["date"].unique())
    new_months = set(df["date"].unique())
    total_months = len(existing_months.union(new_months))
    
    if merged.empty:
        return {"overlapping_months": [], 
                "existing_values": {}, 
                "new_values": {},
                "total_months": total_months, 
                "forecast_data_warning": METRICS_FORECAST_WARNINGS["INSUFFICIENT_HISTORY"].format(total_months=total_months) if total_months < MIN_DATA_FOR_SARIMA else ""
        }
    
    metric_cols = [c for c in df.columns if c != "date" and c in df_existing.columns]

    # Detect if any metric differs between new and old for that month
    diff_mask = merged[[f"{c}_new" for c in metric_cols]].ne(
        merged[[f"{c}_old" for c in metric_cols]].values
    ).any(axis=1)

    differing_months = merged.loc[diff_mask, "date"].dropna().unique().tolist()

    # Extract the existing (old) and new metric values for those differing months
    existing_values = (
        df_existing[df_existing["date"].isin(differing_months)]
        .set_index("date")
        .dropna(axis=1, how="all")
        .apply(lambda r: r.dropna().to_dict(), axis=1)
        .to_dict()
    )

    new_values = (
        df[df["date"].isin(differing_months)]
        .set_index("date")
        .dropna(axis=1, how="all")
        .apply(lambda r: r.dropna().to_dict(), axis=1)
        .to_dict()
    )


    return {
        "overlapping_months": sorted(differing_months),
        "existing_values": existing_values,
        "new_values": new_values,
        "total_months": total_months,
        "forecast_data_warning": METRICS_FORECAST_WARNINGS["INSUFFICIENT_HISTORY"].format(total_months=total_months) if total_months < MIN_DATA_FOR_SARIMA else ""
    }