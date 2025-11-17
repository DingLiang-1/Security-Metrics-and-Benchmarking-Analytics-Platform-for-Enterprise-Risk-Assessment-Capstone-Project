import numpy as np
import pandas as pd
from datetime import datetime, timedelta, timezone
from sklearn.linear_model import LinearRegression
from statsmodels.tsa.statespace.sarimax import SARIMAX
from app.database import db
from app.metric_calculator.constants import MIN_DATA_FOR_SARIMA, DEFAULT_FORECAST_HORIZON, SMAPE_THRESHOLD
from statsmodels.tools.sm_exceptions import ConvergenceWarning
import warnings
import itertools
from sklearn.metrics import mean_squared_error
from app.file_upload.schemas import METRICS_SCHEMA
import statsmodels.api as sm
from scipy.optimize import minimize

SGT = timezone(timedelta(hours=8))

#-- Handles time-series forecasting for both company and industry metrics.
# - update_company_forecast(): generates/retrains company forecasts
# - update_industry_forecast(): generates industry forecasts
# - Uses sMAPE for accuracy evaluation and retraining decision


#-- Utility Helper Functions
def smape(y_true, y_pred):
    y_true, y_pred = np.array(y_true), np.array(y_pred)
    denominator = (np.abs(y_true) + np.abs(y_pred)) / 2.0
    diff = np.abs(y_true - y_pred)
    mask = denominator != 0
    return np.mean(200 * diff[mask] / denominator[mask])  # 0–200% range


def rmse(y_true, y_pred):
    y_true, y_pred = np.array(y_true), np.array(y_pred)
    mask = ~np.isnan(y_true) & ~np.isnan(y_pred)
    if mask.sum() == 0:
        return np.nan
    return np.sqrt(np.mean((y_true[mask] - y_pred[mask]) ** 2))


def clip_forecast_to_valid_range(metric_key, series):
    if metric_key not in METRICS_SCHEMA:
        return series  # skip if not found
    lower, upper = METRICS_SCHEMA[metric_key].get("range", (None, None))
    if lower is not None:
        series = series.clip(lower=lower)
    if upper is not None:
        series = series.clip(upper=upper)
    series = series.replace([np.inf, -np.inf], np.nan).fillna(0)
    return series


#-- Linear Regression Fallback for Continuous Data
def fallback_linear_forecast(series, horizon):
    X = np.arange(len(series)).reshape(-1, 1)
    y = series.values
    model = LinearRegression().fit(X, y)
    future_X = np.arange(len(series), len(series) + horizon).reshape(-1, 1)
    forecast = model.predict(future_X)
    residuals = y - model.predict(X)
    resid_std = np.std(residuals)
    lower = forecast - 1.96 * resid_std
    upper = forecast + 1.96 * resid_std
    forecast_dates = pd.date_range(series.index[-1] + pd.DateOffset(months=1),
                                   periods=horizon, freq="MS")
    df = pd.DataFrame({
        "Date": forecast_dates,
        "Forecast": forecast,
        "Lower": lower,
        "Upper": upper,
        "Model": "LinearRegression",
        "RMSE": np.sqrt(np.mean(residuals ** 2)),
        "sMAPE": smape(y, model.predict(X)),
    })
    return df


#-- SARIMA Grid Search by RMSE for Continuous Data
def grid_search_sarima(series, metric_key, train_frac=0.6):
    series = series.asfreq("MS").dropna()
    n = len(series)
    split_idx = int(train_frac * n)
    train, test = series.iloc[:split_idx], series.iloc[split_idx:]
    pdq = list(itertools.product(range(0, 3), repeat=3))
    seasonal_pdq = [(P, D, Q, 12) for P, D, Q in itertools.product(range(0, 2), repeat=3)]
    best_rmse = np.inf
    best_params = None
    for order in pdq:
        for s_order in seasonal_pdq:
            try:
                model = SARIMAX(train, order=order, seasonal_order=s_order,
                                enforce_stationarity=False, enforce_invertibility=False)
                results = model.fit(disp=False)
                preds = results.get_forecast(steps=len(test)).predicted_mean
                cur_rmse = rmse(test, preds)
                if cur_rmse < best_rmse:
                    best_rmse, best_params = cur_rmse, {"order": order, "seasonal_order": s_order}
            except Exception:
                continue
    if best_params:
        print(f"[GridSearch] {metric_key}: Best RMSE={best_rmse:.3f}, Params={best_params}")
    else:
        print(f"[GridSearch] {metric_key}: No valid SARIMA model found.")
    return best_params


#-- Poisson Regression Fallback for Count Data
def fallback_poisson_regression(series, horizon):
    X = np.arange(len(series)).reshape(-1, 1)
    y = series.values
    X = sm.add_constant(X)
    poisson_model = sm.GLM(y, X, family=sm.families.Poisson()).fit()
    future_X = np.arange(len(series), len(series) + horizon).reshape(-1, 1)
    future_X = sm.add_constant(future_X)
    forecast = poisson_model.predict(future_X)
    forecast_dates = pd.date_range(series.index[-1] + pd.DateOffset(months=1),
                                   periods=horizon, freq="MS")
    df = pd.DataFrame({
        "Date": forecast_dates,
        "Forecast": forecast,
        "Lower": forecast * 0.9,
        "Upper": forecast * 1.1,
        "Model": "PoissonRegression",
        "RMSE": rmse(y, poisson_model.predict(X)),
        "sMAPE": smape(y, poisson_model.predict(X)),
    })
    return df


#-- NB-INGARCH Grid Search by RMSE (with train/test split)
def grid_search_ingarch(series, train_frac=0.6):
    """
    Grid search over small (p,q) set for NB-INGARCH by RMSE using train/test split.
    Returns best order (p,q) and parameter dictionary.
    """
    y = series.values
    n = len(y)
    split_idx = int(train_frac * n)
    y_train, y_test = y[:split_idx], y[split_idx:]

    pq_grid = [(1, 1), (2, 1), (1, 2)]
    best_rmse, best_order, best_params = np.inf, None, None

    def fit_single(y_train, y_test, p, q):
        n_train = len(y_train)
        params0 = np.concatenate(([0.5], np.repeat(0.2, p), np.repeat(0.2, q), [1.0]))
        bounds = [(1e-6, None)] + [(0, 1)] * (p + q) + [(1e-3, None)]

        def loglike(params, y_data):
            ω = params[0]
            α = params[1:1+p]
            β = params[1+p:1+p+q]
            r = params[-1]

            # Refit on full data
            lam = np.zeros_like(y_data, dtype=float)
            lam[0] = np.mean(y_data)
            for t in range(1, len(y_data)):
                lam[t] = ω \
                         + np.sum(α[:min(p, t)] * y_data[t - np.arange(1, min(p, t)+1)]) \
                         + np.sum(β[:min(q, t)] * lam[t - np.arange(1, min(q, t)+1)])
            ll = np.sum(
                sm.families.NegativeBinomial(link=sm.families.links.log()).loglike_obs(
                    y_data, np.log(np.maximum(lam, 1e-8)), [r]
                )
            )
            return -ll, lam

        res = minimize(lambda p_: loglike(p_, y_train)[0], params0, bounds=bounds, method="L-BFGS-B")
        if not res.success:
            return np.inf, None
        ω, α, β, r = res.x[0], res.x[1:1+p], res.x[1+p:1+p+q], res.x[-1]

        # Rolling one-step forecasts on test data
        lam_pred = []
        lam_prev = np.mean(y_train)
        y_hist = list(y_train)
        for yt in y_test:
            lam_t = ω \
                    + np.sum(α[:min(p, len(y_hist))] * np.array(y_hist[-p:][::-1])) \
                    + np.sum(β[:min(q, 1)] * [lam_prev])
            lam_pred.append(lam_t)
            lam_prev = lam_t
            y_hist.append(yt)
        cur_rmse = rmse(y_test, lam_pred)
        return cur_rmse, {"omega": ω, "alpha": α, "beta": β, "r": r}

    for p, q in pq_grid:
        try:
            cur_rmse, cur_params = fit_single(y_train.copy(), y_test.copy(), p, q)
            if cur_rmse < best_rmse:
                best_rmse, best_order, best_params = cur_rmse, (p, q), cur_params
        except Exception:
            continue

    if best_params:
        print(f"[INGARCH] Best order={best_order}, RMSE={best_rmse:.3f}")
        return best_order, best_params
    else:
        print("[INGARCH] No valid INGARCH model found.")
        return None, None


#-- Fit NB-INGARCH using best order/params (refit on full data)
def fit_ingarch_nb(series, horizon, order=None, params=None):
    y = series.values
    n = len(y)
    if order is None or params is None:
        order, params = grid_search_ingarch(series)
    if order is None or params is None:
        print("[INGARCH] No valid model, fallback to Poisson.")
        return fallback_poisson_regression(series, horizon), None

    p, q = order
    ω, α, β, r = params["omega"], params["alpha"], params["beta"], params["r"]

    # Refit on full data
    lam = np.zeros_like(y, dtype=float)
    lam[0] = np.mean(y)
    for t in range(1, n):
        lam[t] = ω \
                 + np.sum(α[:min(p, t)] * y[t - np.arange(1, min(p, t)+1)]) \
                 + np.sum(β[:min(q, t)] * lam[t - np.arange(1, min(q, t)+1)])

    # Forecast
    lam_forecast = [lam[-1]]
    for _ in range(horizon):
        lam_next = ω
        for i in range(p):
            lam_next += α[i] * y[-(i + 1)]
        for j in range(q):
            lam_next += β[j] * lam_forecast[-1]
        lam_forecast.append(lam_next)
    lam_forecast = np.array(lam_forecast[1:])

    forecast_dates = pd.date_range(series.index[-1] + pd.DateOffset(months=1),
                                   periods=horizon, freq="MS")
    df = pd.DataFrame({
        "Date": forecast_dates,
        "Forecast": lam_forecast,
        "Lower": lam_forecast * 0.8,
        "Upper": lam_forecast * 1.2,
        "Model": f"NB-INGARCH{order}",
        "RMSE": rmse(y[1:], lam[1:]),
        "sMAPE": smape(y[1:], lam[1:]),
    })
    return df, {**params, "order": order}


#-- Fit + Forecast Wrapper
# Decides model type based on metric nature:
# - Continuous metrics → SARIMA or Linear Regression
# - Count metrics (e.g., security incidents) → NB-INGARCH or Poisson Regression
def fit_time_series_forecast(series: pd.Series, metric_key: str,
                             horizon: int = DEFAULT_FORECAST_HORIZON,
                             reuse_params=None):

    series = series.asfreq("MS").dropna()
    n = len(series)

    #-- Short series fallback
    if n < MIN_DATA_FOR_SARIMA:
        if "incident" in metric_key.lower():
            print(f"[Forecast] {metric_key}: short series → Poisson fallback")
            return fallback_poisson_regression(series, horizon), None
        else:
            return fallback_linear_forecast(series, horizon), None

    #-- Count-type metrics (INGARCH)
    if "incident" in metric_key.lower():
        try:
            forecast_df, nb_params = fit_ingarch_nb(series, horizon)
            if forecast_df is not None:
                print(f"[INGARCH] {metric_key}: using {forecast_df['Model'].iloc[0]} (RMSE={forecast_df['RMSE'].iloc[0]:.3f})")
                return forecast_df, nb_params
        except Exception as e:
            print(f"[INGARCH] {metric_key}: failed ({e}), fallback to SARIMA")

    #-- Continuous metrics (SARIMA)
    if reuse_params is None:
        best_params = grid_search_sarima(series, metric_key)
        if not best_params:
            return fallback_linear_forecast(series, horizon), None
    else:
        best_params = reuse_params

    try:
        model = SARIMAX(series, order=best_params["order"],
                        seasonal_order=best_params["seasonal_order"],
                        enforce_stationarity=False, enforce_invertibility=False)
        results = model.fit(disp=False)
    except Exception:
        print(f"[SARIMA] {metric_key}: failed to converge, using Linear Regression fallback.")
        return fallback_linear_forecast(series, horizon), None

    fitted = results.fittedvalues
    rmse_val = rmse(series.values[1:], fitted.values[1:])
    smape_val = smape(series.values[1:], fitted.values[1:])
    forecast_obj = results.get_forecast(steps=horizon)
    forecast_df = forecast_obj.summary_frame(alpha=0.05)
    forecast_df = forecast_df.rename_axis("Date").reset_index()
    forecast_df.rename(columns={
        "mean": "Forecast",
        "mean_ci_lower": "Lower",
        "mean_ci_upper": "Upper"
    }, inplace=True)
    forecast_df["Forecast"] = clip_forecast_to_valid_range(metric_key, forecast_df["Forecast"])
    forecast_df["Model"] = f"SARIMA{best_params['order']}{best_params['seasonal_order']}"
    forecast_df["RMSE"] = rmse_val
    forecast_df["sMAPE"] = smape_val
    forecast_df["Generated_At"] = datetime.now(SGT).isoformat()
    return forecast_df, best_params



#---- Build payloads and stage forecasts
def build_forecast_payload(key_filter: dict, collection_name: str, metric_key: str, forecast_df: pd.DataFrame, model_params=None):
    data_records = []
    for _, row in forecast_df.iterrows():
        rec = {
            "metrics_date": row["Date"].strftime("%Y-%m"),
            "forecast": float(row["Forecast"]),
            "generated_at": datetime.now(SGT).isoformat(),
        }
        if "Lower" in row and "Upper" in row:
            rec["lower"] = None if pd.isna(row["Lower"]) else float(row["Lower"])
            rec["upper"] = None if pd.isna(row["Upper"]) else float(row["Upper"])
        data_records.append(rec)

    payload = {
        **key_filter,
        "metric_key": metric_key,
        "model_used": forecast_df["Model"].iloc[0],
        "RMSE": float(forecast_df["RMSE"].iloc[0]),
        "sMAPE": float(forecast_df["sMAPE"].iloc[0]),
        "last_updated_at": datetime.now(SGT).isoformat(),
        "forecast_data": data_records,
    }

    # Add model-specific parameters
    if "SARIMA" in forecast_df["Model"].iloc[0] and model_params is not None:
        payload["sarima_params"] = model_params  # already dict with order + seasonal_order
    elif "NB-INGARCH" in forecast_df["Model"].iloc[0] and model_params is not None:
        payload["ingarch_params"] = model_params

    print(f"[Forecast] Prepared {metric_key} forecast → {collection_name}")

    return payload

#--* 1. COMPANY FORECAST PIPELINE
def prepare_company_forecasts(user_id: str, company_hist_doc: dict = None):
    print(f"[Forecast] Preparing company forecasts for {user_id}")
    results = {}

    doc = company_hist_doc
    if not doc or not doc.get("data"):
        print(f"[Forecast] No company metrics found for {user_id}.")
        return results

    rows = []
    for entry in doc["data"]:
        date = entry.get("metrics_date")
        metrics = entry.get("metrics", {})
        if metrics:
            row = {"Date": date}
            row.update(metrics)
            rows.append(row)

    df = pd.DataFrame(rows)
    df["Date"] = pd.to_datetime(df["Date"], format="%Y-%m")
    df = df.sort_values("Date")

    metric_cols = [c for c in df.columns if c != "Date"]

    for metric in metric_cols:
        series = df.set_index("Date")[metric].dropna()
        if len(series) < MIN_DATA_FOR_SARIMA:
            continue
        
        # Find from existing forecasts
        prev = db.find_one(
            {"user_id": user_id, "metric_key": metric},
            "company_metrics_forecasts"
        )
        reuse_params = None

        # Reuse SARIMA or INGARCH parameters if previously saved
        if prev and "SARIMA" in prev.get("model_used", "") and prev.get("sarima_params"):
            reuse_params = prev["sarima_params"]
        elif prev and "NB-INGARCH" in prev.get("model_used", "") and prev.get("ingarch_params"):
            reuse_params = prev["ingarch_params"]

        forecast_df, params = fit_time_series_forecast(
            series, metric, DEFAULT_FORECAST_HORIZON, reuse_params
        )

        # retrain if accuracy poor or params missing
        if forecast_df["sMAPE"].iloc[0] > SMAPE_THRESHOLD or params is None:
            print(f"[Forecast] {metric}: sMAPE too high or no valid model → retraining.")
            forecast_df, params = fit_time_series_forecast(
                series, metric, DEFAULT_FORECAST_HORIZON, reuse_params=None
            )

        payload = build_forecast_payload(
            {"user_id": user_id}, "company_metrics_forecasts", metric, forecast_df, params
        )
        results[metric] = payload 

    print(f"[Forecast] Completed forecasts for {user_id}")
    print("-----------------------------------------------------------")
    return results

#--* 2. INDUSTRY AVERAGE FORECAST PIPELINE
def prepare_industry_forecasts(industry_hist_docs: dict = None, company_latest_month=None):
    print("[Forecast] Preparing industry forecasts")
    results = {}

    if not industry_hist_docs:
        print("[Forecast] No industry historical data found.")
        return results
    
    docs = industry_hist_docs.values() 
    
    for doc in docs:
        metric = doc["metric_key"]
        df = pd.DataFrame(doc["data"])
        df["Date"] = pd.to_datetime(df["metrics_date"], format="%Y-%m")
        df = df.dropna(subset=["industry_avg_value"]).sort_values("Date")

        series = df.set_index("Date")["industry_avg_value"]

        # Compute forecast horizon dynamically
        horizon = DEFAULT_FORECAST_HORIZON
        if company_latest_month:
            company_latest = pd.to_datetime(company_latest_month, format="%Y-%m")
            industry_latest = series.index.max()
            months_ahead = max(
                0,
                (industry_latest.year - company_latest.year) * 12
                + (industry_latest.month - company_latest.month),
            )
            horizon = max(0, DEFAULT_FORECAST_HORIZON - months_ahead)

        if horizon == 0:
            print(f"[Forecast] Skipping {metric}: industry already ahead of company horizon.")
            continue
        
        # Find previously generated industry forecasts
        prev = db.find_one({"metric_key": metric}, "industry_metrics_forecasts")
        reuse_params = None

        # Reuse parameters if available
        if prev and "SARIMA" in prev.get("model_used", "") and prev.get("sarima_params"):
            reuse_params = prev["sarima_params"]
        elif prev and "NB-INGARCH" in prev.get("model_used", "") and prev.get("ingarch_params"):
            reuse_params = prev["ingarch_params"]

        forecast_df, params = fit_time_series_forecast(series, metric, horizon, reuse_params)

        if forecast_df["sMAPE"].iloc[0] > SMAPE_THRESHOLD or params is None:
            print(f"[Forecast] Industry {metric}: sMAPE too high or no valid model → retraining.")
            forecast_df, params = fit_time_series_forecast(series, metric, horizon, reuse_params=None)

        payload = build_forecast_payload(
            {"metric_key": metric}, "industry_metrics_forecasts", metric, forecast_df, params
        )
        results[metric] = payload

    print("[Forecast] Prepared industry forecasts successfully.")
    print("-----------------------------------------------------------")
    return results