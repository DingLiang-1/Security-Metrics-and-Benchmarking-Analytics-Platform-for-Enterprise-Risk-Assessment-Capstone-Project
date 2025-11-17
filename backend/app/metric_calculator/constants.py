DEFAULT_FORECAST_HORIZON = 6  # forecast 6 months ahead
SMAPE_THRESHOLD = 200.0 # retrain model if sMAPE > 25%
MIN_DATA_FOR_SARIMA = 36 # require to have min 36 months of data

# Unified dictionary for all metrics, including label (readable name) and definition
METRIC_INFO = {
    "mean_time_to_patch_days": {
        "label": "Mean Time to Patch (days)",
        "definition": "Average number of days taken to apply a security patch after it is released by the vendor.",
    },
    "patch_compliance_pct": {
        "label": "Patch Compliance Rate (%)",
        "definition": "Percentage of vulnerabilities that are patched within the organisation's defined service-level agreement.",
    },
    "mean_time_to_detect_mins": {
        "label": "Mean Time to Detect (minutes)",
        "definition": "Average time (in minutes) taken to detect a cybersecurity threat or incident after the initial compromise.",
    },
    "mean_time_to_contain_hours": {
        "label": "Mean Time to Contain (hours)",
        "definition": "Average time (in hours) taken to isolate or contain a detected threat to prevent its spread across systems.",
    },
    "mean_time_to_resolve_days": {
        "label": "Mean Time to Resolve (days)",
        "definition": "Average number of days taken to fully remediate or recover from a detected incident.",
    },
    "system_availability_pct": {
        "label": "System Availability (%)",
        "definition": "Percentage of time that systems are operational and accessible during a given period.",
    },
    "security_incidents_count": {
        "label": "No. of Security Incidents",
        "definition": "Total count of confirmed cybersecurity incidents detected in the month.",
    },
    "phishing_simulation_click_rate_pct": {
        "label": "Phishing Simulation Click Rate (%)",
        "definition": "Percentage of employees who clicked on links in simulated phishing exercises during security awareness tests.",
    },
    "training_completion_rate_pct": {
        "label": "Training Completion Rate (%)",
        "definition": "Percentage of employees who have completed mandatory security awareness training.",
    },
}