#-- Contains resusable functions for file upload across multiple datasets
# 1. ingest_core: Main data upload function + generic checks
# 2. filter_and_align_columns: Retrieve only data associated with the required columns

import io
from pathlib import Path
from datetime import datetime
import pandas as pd
from fastapi import UploadFile, HTTPException
from .constants import ALLOWED_EXTS, ALLOWED_MIME_BY_EXT, MAX_SIZE_BYTES
from .schemas import check_for_required_cols, check_missing_values_in_required_cols, ensure_non_empty


#---- Helper functions ----
# Extracts the file extension (e.g. "metrics.xlsx" --> ".xlsx")
# used to decide whether to read_excel() or read_csv() subsequently
def ext(name: str) -> str:
    return Path(name).suffix.lower()

# Checks if the nature of the file matches the extension
def mime_ok(file_ext: str, mime: str | None) -> bool:
    allow = ALLOWED_MIME_BY_EXT.get(file_ext)
    return True if allow is None else mime in allow

# Parses file content, converting all NaN to None
def parse_tabular(content: bytes, ext: str):
    if ext == ".csv":
        df = pd.read_csv(io.BytesIO(content))
        df.columns = df.columns.str.strip().str.lower()
    else:
        df = pd.read_excel(io.BytesIO(content), sheet_name=0)
        df.columns = df.columns.str.strip().str.lower()
    # Convert NaN --> None 
    df = df.astype(object).where(pd.notna(df), None)
    return df


#---- Main shared file ingestion code ----
# Parsing of file + Generic validation for metrics + vulnerabilities datasets
# Checks 1 - 3 (File-Level Check): Throw exception immediately when any of the errors are encountered.
# Checks 4 - 6 (Columns Check): Throw exceptions together.
async def ingest_core(file: UploadFile, category: str, required_columns: list[str]):
    
    # 1. Check file type
    invalid_file_errors = []
    file_ext = ext(file.filename)
    if file_ext not in ALLOWED_EXTS:
        invalid_file_errors.append()
        raise HTTPException(400, "Only .csv or .xlsx files are allowed.")
    if not mime_ok(file_ext, file.content_type):
        raise HTTPException(400, f"Unexpected MIME type '{file.content_type}' for {file_ext}.")

    # 2. Enforce size limit (using streaming logic)
    bytes_read = 0
    buf = bytearray()
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        bytes_read += len(chunk)
        if bytes_read > MAX_SIZE_BYTES:
            raise HTTPException(413, "File too large (max 10 MB).")
        buf.extend(chunk)
    await file.close()

    # Parse into dataframe
    try:
        df = parse_tabular(bytes(buf), file_ext)
    except Exception as e:
        raise HTTPException(400, f"Failed to parse file: {e!s}")

    # 3. Empty data
    empty_err = ensure_non_empty(df)
    if empty_err:
        raise HTTPException(status_code=422, detail={
            "code": "EMPTY_DATA",
            "message": empty_err
    })

    # 4. Missing required columns
    diff = check_for_required_cols(df.columns.tolist(), required_columns)
    if diff["missing"]:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "MISSING_REQUIRED_COLUMNS",
                "message": f"Missing required column(s): {', '.join(diff['missing'])}",
            },
        )

    # 5. Duplicate required columns
    if diff["duplicates"]:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "DUPLICATE_REQUIRED_COLUMNS",
                "message": f"Duplicate required column(s) detected: {', '.join(diff['duplicates'])}"
            }
        )

    # 6. Check for any missing value in required columns
    missing_val_cols, missing_val_count = check_missing_values_in_required_cols(df, required_columns)
    if missing_val_cols:
        raise HTTPException(
            status_code = 422,
            detail={
                "code": "MISSING_VALUES_IN_REQUIRED_COLUMNS",
                "message": f"{missing_val_count} missing values found in required columns: {', '.join(missing_val_cols)}"
            }
        )

    # Basic warnings: 
    # Extra cols (that are not in required cols) found in the file
    warnings = []
    if diff["extra"]:
        warnings.append({
            "code": "EXTRA_COLUMNS",
            "message": f"Extra columns detected: {', '.join(diff['extra'])}"
        })

    # Return processed payload
    return {
        "ingestion_date": datetime.utcnow(),
        "filename": file.filename,
        "dataframe": df,
        "warnings": warnings if warnings else None
    }