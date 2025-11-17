from typing import Optional
from uuid import uuid4
from datetime import datetime, timezone, timedelta
from pathlib import Path
import pandas as pd
import time

from fastapi import UploadFile, Request, BackgroundTasks
from fastapi.responses import JSONResponse
from starlette import status

from app.database import db
from app.file_upload.schemas import REQUIRED_COLUMNS
from app.file_upload.utils import (ext, mime_ok, parse_tabular)
from app.file_upload.constants import (ALLOWED_EXTS, MAX_SIZE_BYTES)
from app.file_upload.api.vulnerability_api import validate_cves_nvd

# Paths
BASE_DIR = Path(__file__).resolve().parents[2]
STAGING_ROOT = BASE_DIR / "uploads_tmp" / "network"
STAGING_ROOT.mkdir(parents=True, exist_ok=True)

# Common JSON helpers
def json_error(message: str, slot: str, errors=None):
    # Convert any dicts into readable strings
    formatted = []
    if isinstance(errors, dict):
        for k, v in errors.items():
            formatted.append(f"{k}: {', '.join(map(str, v)) if isinstance(v, list) else v}")
    elif isinstance(errors, list):
        formatted = [str(e) for e in errors]
    elif errors is not None:
        formatted = [str(errors)]
    else:
        formatted = [message]

    return JSONResponse({
        "status": "error",
        "message": message,
        "errors": formatted,
        "slot": slot
    }, status_code=422)

def json_success(slot: str, message: str, warnings=None):
    return JSONResponse({
        "status": "pending",
        "message": message,
        "warnings": warnings or [],
        "slot": slot
    }, status_code=status.HTTP_201_CREATED)

async def temp_upload_network(request: Request, file: UploadFile):
    """
    Handles sequential 5-step upload flow:
    1) assets
    2) asset_functional_dependencies
    3) components
    4) component_functional_dependencies
    5) vulnerabilities

    Each step validates its file immediately.
    """

    # ---- Setup and Basic Validation ----
    file_ext = ext(file.filename)
    if file_ext not in ALLOWED_EXTS:
        return json_error(f"Only {', '.join(ALLOWED_EXTS)} files are allowed.", "unknown")
    if not mime_ok(file_ext, file.content_type):
        return json_error(f"Unexpected MIME type '{file.content_type}' for {file_ext}.", "unknown")

    # Get or create batch id
    bid: Optional[str] = request.cookies.get("network_batch")
    new_batch = False
    if not bid:
        bid = str(uuid4())
        new_batch = True
    staging_dir = STAGING_ROOT / bid
    staging_dir.mkdir(parents=True, exist_ok=True)

    # Utility: check existence of previous uploads
    def exists(name: str) -> bool:
        return (staging_dir / f"{name}.csv").exists() or (staging_dir / f"{name}.xlsx").exists()

    # Determine the slot explicitly from frontend
    form = await request.form()
    slot = form.get("step")

    # Always overwrite existing file if user reuploads the same step
    target_path = staging_dir / f"{slot}{file_ext}"
    if target_path.exists():
        target_path.unlink()  # remove old invalid version before saving new one

    # Save file temporarily
    target_path = staging_dir / f"{slot}{file_ext}"
    bytes_written = 0
    with target_path.open("wb") as f:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            bytes_written += len(chunk)
            if bytes_written > MAX_SIZE_BYTES:
                target_path.unlink(missing_ok=True)
                return json_error("File too large (max 10MB).", slot)
            f.write(chunk)
    await file.close()

    # ---- Parse and Validate ----
    try:
        df = pd.read_csv(target_path) if file_ext == ".csv" else pd.read_excel(target_path)
    except Exception as e:
        target_path.unlink(missing_ok=True)
        return json_error(f"Unable to parse {slot}: {e}", slot)

    # ---- Validation accumulator ----
    errors = []

    # Required columns
    required_cols = REQUIRED_COLUMNS.get(slot, [])
    missing_cols = [c for c in required_cols if c not in df.columns]
    if missing_cols:
        errors.append(f"Missing required columns: {', '.join(missing_cols)}")

    # NA check
    if df.isnull().any().any():
        errors.append("File contains missing (NA) values. Please clean before upload.")

    # ---- Step-Specific Validations ----

    # assets only have the basic checks so skip it     
    if slot == "asset_functional_dependencies":
        assets_path = staging_dir / "assets.csv"
        if not assets_path.exists():
            errors.append("Upload Assets.csv first before Asset Functional Dependencies.")
        else:
            assets_df = pd.read_csv(assets_path)

            if "src_asset_id" in df.columns and "dst_asset_id" in df.columns:
                same = df.loc[df["src_asset_id"] == df["dst_asset_id"]]
                if not same.empty:
                    # Collect the offending pairs for clearer feedback
                    pairs = same[["src_asset_id", "dst_asset_id"]].drop_duplicates().values.tolist()
                    formatted_pairs = [f"({src} → {dst})" for src, dst in pairs]
                    errors.append(
                        f"Self-referencing assets found where src_asset_id = dst_asset_id: {', '.join(formatted_pairs)}."
                    )

                invalid_src = df.loc[~df["src_asset_id"].isin(assets_df["asset_id"]), "src_asset_id"].unique().tolist()
                invalid_dst = df.loc[~df["dst_asset_id"].isin(assets_df["asset_id"]), "dst_asset_id"].unique().tolist()
                if invalid_src:
                    errors.append(f"Invalid src_asset_id(s): {', '.join(map(str, invalid_src))}")
                if invalid_dst:
                    errors.append(f"Invalid dst_asset_id(s): {', '.join(map(str, invalid_dst))}")

    elif slot == "components":
        assets_path = staging_dir / "assets.csv"
        if not assets_path.exists():
            errors.append("Upload Assets.csv first before Components.")
        else:
            assets_df = pd.read_csv(assets_path)
            if "asset_id" in df.columns:
                invalid_assets = df.loc[~df["asset_id"].isin(assets_df["asset_id"]), "asset_id"].unique().tolist()
                if invalid_assets:
                    errors.append(f"Invalid asset_id(s) not found in Assets.csv: {', '.join(map(str, invalid_assets))}")

    elif slot == "component_functional_dependencies":
        comp_path = staging_dir / "components.csv"
        if not comp_path.exists():
            errors.append("Upload Components.csv first before Component Functional Dependencies.")
        else:
            components_df = pd.read_csv(comp_path)
            if "src_component_id" in df.columns and "dst_component_id" in df.columns:
                same = df.loc[df["src_component_id"] == df["dst_component_id"]]
                if not same.empty:
                    # Collect offending pairs for clearer feedback
                    pairs = same[["src_component_id", "dst_component_id"]].drop_duplicates().values.tolist()
                    formatted_pairs = [f"({src} → {dst})" for src, dst in pairs]
                    errors.append(
                        f"Self-referencing components found where src_component_id = dst_component_id: "
                        f"{', '.join(formatted_pairs)}."
                    )

                invalid_src = df.loc[~df["src_component_id"].isin(components_df["component_id"]), "src_component_id"].unique().tolist()
                invalid_dst = df.loc[~df["dst_component_id"].isin(components_df["component_id"]), "dst_component_id"].unique().tolist()
                if invalid_src:
                    errors.append(f"Invalid src_component_id(s): {', '.join(map(str, invalid_src))}")
                if invalid_dst:
                    errors.append(f"Invalid dst_component_id(s): {', '.join(map(str, invalid_dst))}")

            allowed_values = {"ER-1","ER-2","IR-1","IR-2","DR-1","DR-2","SR-1","SCR-1","NR1"}
            if "functional_dependency" in df.columns:
                invalid_vals = df.loc[~df["functional_dependency"].isin(allowed_values), "functional_dependency"].unique().tolist()
                if invalid_vals:
                    errors.append(f"Invalid functional_dependency values: {', '.join(map(str, invalid_vals))}")

    elif slot == "vulnerabilities":
        comp_path = staging_dir / "components.csv"
        if not comp_path.exists(): # Shouldn't happen but a saftey net
            errors.append("Upload Components.csv first before Vulnerabilities.")
        else:
            components_df = pd.read_csv(comp_path)
            if "component_id" in df.columns:
                invalid_components = df.loc[~df["component_id"].isin(components_df["component_id"]), "component_id"].unique().tolist()
                if invalid_components:
                    errors.append(f"Invalid component_id(s): {', '.join(map(str, invalid_components))}")

            cve_list = df["cve_id"].dropna().astype(str).unique().tolist()
            invalid_cves = await validate_cves_nvd(cve_list)

            if invalid_cves:
                formatted = ", ".join(invalid_cves)
                errors.append(
                    "The following CVE ID(s) could not be validated via NVD: "
                    f"{formatted}. Please double-check that each CVE ID is valid."
                )

    # ---- Return accumulated errors ----
    if errors:
        target_path.unlink(missing_ok=True)
        return json_error("Validation failed. Please fix the following issues:", slot, errors)    

    # ---- Success Response ----
    have_all = all(exists(n) for n in [
        "assets", "asset_functional_dependencies", "components", "component_functional_dependencies", "vulnerabilities"
    ])
    msg = f"{slot} uploaded and validated successfully."
    resp = json_success(slot, msg)

    # Set cookie for session persistence
    if new_batch:
        resp.set_cookie(
            key="network_batch",
            value=bid,
            httponly=True,
            samesite="lax",
            max_age=60 * 60 * 2,  # 2 hours
        )

    # If all files exist, insert into DB and clean up   
    if have_all:
        resp = JSONResponse({
            "status": "summary",
            "message": "All files validated successfully. Ready for final commit."
        }, status_code=200)
        return resp
    
    return resp


# Helper to format files to desired format in mongodb
def read_csv_with_meta(path: Path):
    df = pd.read_csv(path)
    return {
        "filename": path.name,
        "columns": df.columns.tolist(),
        "data": df.to_dict(orient="records"),
    }

# network upload for all 5 files
async def upload_network(request, user_id: str):
    """
    Commits all staged network CSVs into MongoDB and cleans up temporary files.
    """
    bid = request.cookies.get("network_batch")
    if not bid:
        return JSONResponse({"error": "No active batch found."}, status_code=400)

    staging_dir = STAGING_ROOT / bid
    if not staging_dir.exists():
        return JSONResponse({"error": "Staging folder not found."}, status_code=400)

    sgt = timezone(timedelta(hours=8))
    ingestion_date = datetime.now(sgt)

    # Merge all staged CSVs into one structured document
    final_doc = {
        "user_id": user_id,
        "ingestion_date": ingestion_date,
        "assets": read_csv_with_meta(staging_dir / "assets.csv"),
        "asset_functional_dependencies": read_csv_with_meta(
            staging_dir / "asset_functional_dependencies.csv"
        ),
        "components": read_csv_with_meta(staging_dir / "components.csv"),
        "component_functional_dependencies": read_csv_with_meta(
            staging_dir / "component_functional_dependencies.csv"
        ),
        "vulnerabilities": read_csv_with_meta(staging_dir / "vulnerabilities.csv"),
    }

    # Insert into MongoDB
    result = db.insert_one(final_doc, collection_name="network")

    # needed to trigger 
    upload_id = str(result.inserted_id)

    # Clean up staging directory
    for p in staging_dir.glob("*"):
        p.unlink(missing_ok=True)
    staging_dir.rmdir()

    # Return response
    return {
        "status": "done",
        "message": "Network data committed successfully.",
        "upload_id": upload_id,
    }