from datetime import datetime, timezone, timedelta
import pandas as pd
from fastapi import HTTPException

from app.database import db
from app.file_upload.utils import ingest_core
from app.file_upload.schemas import REQUIRED_COLUMNS
from app.file_upload.api.vulnerability_api import validate_cves_nvd

async def upload_vulnerabilities(file, user_id: str):
    payload = await ingest_core(
        file=file,
        category="vulnerabilities",
        required_columns=REQUIRED_COLUMNS["vulnerabilities"]
    )
    df = payload["dataframe"]

    df = df[[col for col in REQUIRED_COLUMNS["vulnerabilities"] if col in df.columns]]
    errors = []

    try:
        # --- Missing Columns ---
        missing_cols = [c for c in REQUIRED_COLUMNS["vulnerabilities"] if c not in df.columns]
        if missing_cols:
            errors.append(f"Missing required columns: {', '.join(missing_cols)}")

        # --- NULL / NA Values ---
        if df[REQUIRED_COLUMNS["vulnerabilities"]].isnull().any().any():
            na_cols = df.columns[df.isnull().any()].tolist()
            errors.append(f"NULL/NA values found in required columns: {', '.join(na_cols)}")

        # --- Validate Components Reference (latest by user) ---
        components_doc = db.find_one(
            {"user_id": user_id},
            collection_name="network",
            sort=[("ingestion_date", -1)]
        )

        if not components_doc or "components" not in components_doc:
            errors.append("No components data found in database. Please upload network data first.")
        else:
            components_obj = components_doc.get("components")

            if not components_obj or "data" not in components_obj or "columns" not in components_obj:
                errors.append("Invalid structure for components data in network collection — missing 'columns' or 'data'.")
            else:
                components_df = pd.DataFrame(components_obj["data"])

                if "component_id" not in components_df.columns:
                    errors.append("Components dataset is missing 'component_id' column.")
                else:
                    invalid_components = df.loc[
                        ~df["component_id"].isin(components_df["component_id"]),
                        "component_id"
                    ].unique().tolist()

                    if invalid_components:
                        formatted = ", ".join(map(str, invalid_components))
                        errors.append(
                            f"Invalid component_id reference(s): {formatted}. "
                            f"Please verify the components in your file or ensure the latest components file is uploaded."
                        )

        # --- Validate CVEs via API ---
        cve_list = df["cve_id"].dropna().astype(str).unique().tolist()
        invalid_cves = await validate_cves_nvd(cve_list)

        if invalid_cves:
            formatted = ", ".join(invalid_cves)
            errors.append(
                "The following CVE ID(s) could not be validated via NVD: "
                f"{formatted}. Please double-check that each CVE ID is valid."
            )

        # --- Raise accumulated errors ---
        if errors:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "VALIDATION_ERRORS",
                    "message": "Vulnerabilities file validation failed.",
                    "errors": errors,
                },
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "code": "VALIDATION_ERROR",
                "message": f"Unexpected error during vulnerabilities validation: {e}",
            },
        )

  
    # --- Store validated data ---
    sgt = timezone(timedelta(hours=8))
    ingestion_date = datetime.now(sgt)
    doc = {
        "user_id": user_id,
        "ingestion_date": ingestion_date,
        "filename": payload["filename"],
        "columns": REQUIRED_COLUMNS["vulnerabilities"],
        "data": df.to_dict(orient="records"),
    }

    result = db.insert_one(doc, collection_name="vulnerabilities")
    upload_id = str(result.inserted_id)

    return {
        "success": True,
        "status": "upload_success",
        "message": "Vulnerabilities file uploaded successfully.",
        "filename": payload["filename"],
        "upload_id": upload_id,
    }
