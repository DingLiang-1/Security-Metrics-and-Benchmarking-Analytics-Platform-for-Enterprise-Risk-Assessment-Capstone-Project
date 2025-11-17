#-- Contains functions tied to the data schema
from datetime import datetime
from collections import Counter
import pandas as pd
import re

METRICS_SCHEMA = {
    "date": {
        "type": "date",
        "required": True,
        "range": None
    },
    "mean_time_to_patch_days": {
        "type": "float",
        "required": True,
        "range": (0, None)
    },
    "patch_compliance_pct": {
        "type": "float",
        "required": True,
        "range": (0, 100)
    },
    "mean_time_to_detect_mins": {
        "type": "float",
        "required": True,
        "range": (0, None)
    },
    "mean_time_to_contain_hours": {
        "type": "float",
        "required": True,
        "range": (0, None)
    },
    "mean_time_to_resolve_days": {
        "type": "float",
        "required": True,
        "range": (0, None)
    },
    "security_incidents_count": {
        "type": "int",
        "required": True,
        "range": (0, None)
    },
    "system_availability_pct": {
        "type": "float",
        "required": True,
        "range": (0, 100)
    },
    "phishing_simulation_click_rate_pct": {
        "type": "float",
        "required": True,
        "range": (0, 100)
    },
    "training_completion_rate_pct": {
        "type": "float",
        "required": True,
        "range": (0, 100)
    }
}

# Expected headers for each dataset type
REQUIRED_COLUMNS = {
    "metrics": list(METRICS_SCHEMA.keys()),
    # infrastructure network datasets
    "assets": ["asset_id", "asset", "host", "host_id", "zone", "owner", "business_service", "business_criticality"],
    "asset_functional_dependencies": ["src_asset_id", "dst_asset_id"],
    "components": ["component_id", "asset_id", "vendor", "product_name"],
    "component_Functional_dependencies": ["src_component_id", "dst_component_id", "functional_dependency"], 
    "vulnerabilities": ["component_id", "cve_id"],
}

#-- Check if there are missing/extra columns compared to required columns
def check_for_required_cols(columns: list[str], required: list[str]) -> dict:
    # Lowercase, remove spaces and punctuation for loose matching
    def normalise_col(name: str) -> str:
        return re.sub(r'[^a-z0-9]', '', name.strip().lower())

    # mapping normalised name to ori name
    normalised_all_dict = {normalise_col(c): c for c in columns}
    normalised_required_dict = {normalise_col(r): r for r in required}

    # 1. Find missing: required cols whose normalised form not found 
    missing = [
        ori_required 
        for norm_required, ori_required in normalised_required_dict.items()
        if norm_required not in normalised_all_dict
    ]

    # 2. Find extra: uploaded cols whose normalised form not in required set
    extra = [
        ori_all
        for norm_all, ori_all in normalised_all_dict.items()
        if norm_all not in normalised_required_dict
    ]

    # 3. Find duplicate cols for required cols
    normalised_all = [normalise_col(c) for c in columns]
    normalised_required = set(normalised_required_dict.keys())
    counts = Counter([c for c in normalised_all if c in normalised_required])
    duplicates = [
        orig_col
        for norm_col, orig_col in zip(normalised_all, columns)
        if counts[norm_col] > 1 and norm_col in normalised_required
    ]

    return {"missing": missing, "extra": extra, "duplicates": duplicates}


def check_missing_values_in_required_cols(df: pd.DataFrame, required: list[str]):
    missing_cols = []
    total_missing = 0
    for col in required:
        if col in df.columns:
            mask = df[col].isna() | (df[col].astype(str).str.strip() == "")
            if mask.any():
                missing_cols.append(col)
                total_missing += mask.sum()
    return missing_cols, total_missing


def ensure_non_empty(df: pd.DataFrame):
    if df is None or df.empty or df.shape[0] == 0 or df.shape[1] == 0:
        return "Uploaded file is empty or has no valid data."
    return None