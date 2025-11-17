#-- Shared constants for all file-upload datasets

# Allowed data upload file types
ALLOWED_EXTS = {".csv", ".xlsx"}

ALLOWED_MIME_BY_EXT = {
    ".csv": {"text/csv", "application/vnd.ms-excel"},
    ".xlsx": {
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.ms-excel",
    },
}

# Max file size allowed
MAX_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB limit


#---- Error Messages
#-- 1. Metrics Data
METRICS_VALUES_ERRORS = {
    "INVALID_DATE_FORMAT": "Invalid or unparseable dates found in columns: {cols}. Expected format: YYYY-MM.",
    "NON_NUMERIC_VALUES": "Non-numeric values found in columns: {cols}.",
    "NON_INTEGER_VALUES": "Non-integer values found in columns: {cols}.",
    "OUT_OF_RANGE": "'{col}' contains values outside the valid range ({range_text}).",
    "RANGE_VIOLATION_SUMMARY": "Values outside expected range detected.",
    "VALIDATION_FAILED": "Validation failed for uploaded metrics dataset. Please rectify them before uploading again.",
}

METRICS_LOGIC_ERRORS = {
    "PATCH_COMPLIANCE_CONFLICT": "Mean Time to Patch > 0 while Patch Compliance is 0%. Patch durations should not exist when no patches were applied.",
    "ZERO_TIME_WITH_INCIDENTS": {
        "DETECT": "Mean Time to Detect = 0 with Security Incidents Count > 0. Detection cannot be instantaneous."
    },
    "INCIDENT_ZERO_WITH_TIMES": {
        "DETECT": "Security Incident Count = 0 while Mean Time to Detect > 0. Detection duration cannot exist when no incidents are recorded."
    },
    "SUMMARY": "Cross-metric logical validation failed. Please correct inconsistent data before uploading again."
}

METRICS_LOGIC_WARNINGS = {
    "HIGH_AVAIL_MANY_INCIDENTS": "System Availability remains high (>99.9%) despite multiple Security Incidents (>5).",
    "AVAIL_FLUCTUATION": "System Availability fluctuates by more than 5% between months.",
    "AVAIL_DROP_NO_INCIDENTS": "System Availability dropped sharply (>5%) while Security Incidents = 0.",
    "ZERO_TIME_WITH_INCIDENTS": {
        "CONTAIN": "Mean Time to Contain = 0 with Security Incidents Count > 0. Note that this suggests that the security incidents detected have not been contained in those month(s).",
        "RESOLVE": "Mean Time to Resolve = 0 with Security Incidents Count > 0. Note that this suggests that the security incidents detected have not been resolved in those month(s)."
    },
    "INCIDENT_ZERO_WITH_TIMES": {
        "CONTAIN": "Security Incident Count = 0 while Mean Time to Contain > 0. Note that this suggests that containment happened in a later month, after detection.",
        "RESOLVE": "Security Incident Count = 0 while Mean Time to Resolve > 0. Note that this suggests that recovery happened in a later month, after detection."
    }
}

METRICS_TEMPORAL_ERRORS = {
    "DUPLICATE_MONTHS": "Duplicate month entries found: {months}. Each YYYY-MM must appear only once per upload.",
    "MISSING_MONTHS_WITHIN_FILE": "Missing month(s) detected within uploaded data: {months}. Ensure all months between the first and last are included.",
    "GAP_FROM_EXISTING_DATA": (
        "There is a gap of {gap} month(s) between the latest stored data ({latest}) "
        "and your new upload starting from {first}. Please ensure that data for all months in between are included."
    )
}

METRICS_OVERWRITE_RESPONSES = {
    "CONFLICT_MESSAGE": "The following months already exist in the database: {months}. Do you want to overwrite them?",
}

METRICS_FORECAST_WARNINGS = {
    "INSUFFICIENT_HISTORY": (
        "Only {total_months} months of data detected in the newly uploaded file and the records in the database. "
        "It is advisable to include at least 3 years (≥ 36 months) of data "
        "to improve the accuracy and stability of time-series forecasts."
    )
}