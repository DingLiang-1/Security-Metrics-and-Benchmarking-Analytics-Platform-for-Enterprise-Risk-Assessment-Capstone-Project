import io
import pandas as pd
from datetime import datetime, timezone, timedelta
from app.database import db
from app.metric_calculator.metric_processing_service import (
    prepare_company_historical_metrics,
    prepare_industry_historical_metrics,
)
from app.metric_calculator.metric_forecasting_service import (
    prepare_company_forecasts,
    prepare_industry_forecasts,
)
import traceback
from app.security_score.services.security_score_updater import recompute_and_upsert_security_score
from app.calculation_status.services.calculation_status import trigger_start_calculation, trigger_end_calculation

SGT = timezone(timedelta(hours=8))

#-- Background task for processed metrics data upload
# 1. Prepare company & industry historical metrics
# 2. Generate forecasts (company + industry)
# 3. Atomically commit all datasets to MongoDB

def process_and_commit_metrics_job(df, ingestion_date, overwrite, user_id):
    print(f"[BackgroundJob] Started processing job for {user_id}")
    start_time = datetime.now(SGT)
    
    # trigger is calculating flag
    trigger_start_calculation('metric',user_id)
    trigger_start_calculation('posture', user_id)
    
    try:
        #-- 1. Prepare all datasets in memory
        print(f"[BackgroundJob] Preparing historical metrics for {user_id}...")
        company_hist_doc = prepare_company_historical_metrics(df, ingestion_date, overwrite, user_id)
        industry_hist_docs = prepare_industry_historical_metrics(user_id, company_hist_doc)

        print(f"[BackgroundJob] Generating forecasts for {user_id}...")
        company_fcst_docs = prepare_company_forecasts(user_id, company_hist_doc)
        industry_fcst_docs = prepare_industry_forecasts(industry_hist_docs)

        #-- 2. Atomically commit everything 
        print(f"[BackgroundJob] Committing all metrics + forecasts atomically...")

        with db.client.start_session() as session:
            with session.start_transaction():
                # Company historical metrics
                db.find_one_and_update(
                    {"user_id": user_id},
                    {"$set": company_hist_doc},
                    collection_name="company_historical_metrics",
                    upsert=True,
                )

                # Industry historical metrics
                for metric_key, doc in industry_hist_docs.items():
                    db.find_one_and_update(
                        {"metric_key": metric_key},
                        {"$set": doc},
                        collection_name="industry_historical_metrics",
                        upsert=True,
                    )

                # Company forecasts
                for metric_key, doc in company_fcst_docs.items():
                    db.find_one_and_update(
                        {"user_id": user_id, "metric_key": metric_key},
                        {"$set": doc},
                        collection_name="company_metrics_forecasts",
                        upsert=True,
                    )

                # Industry forecasts
                for metric_key, doc in industry_fcst_docs.items():
                    db.find_one_and_update(
                        {"metric_key": metric_key},
                        {"$set": doc},
                        collection_name="industry_metrics_forecasts",
                        upsert=True,
                    )

        print(f"[BackgroundJob] Completed atomic commit for {user_id}")

        #-- Updating of security posture score
        try:
            recompute_and_upsert_security_score(user_id=user_id)
            print(f"[BackgroundJob] Security posture score recomputed for {user_id}")
        except Exception as e:
            print(f"[BackgroundJob] Failed to update security score for {user_id}: {e}")

    except Exception as e:
        print(f"[BackgroundJob] ERROR while processing job for {user_id}: {e}")
        traceback.print_exc()
    finally:
        # trigger end of calculation flag
        trigger_end_calculation('metric', user_id)
        trigger_end_calculation('posture', user_id)
        duration = (datetime.now(SGT) - start_time).total_seconds()
        print(f"[BackgroundJob] Finished for {user_id} in {duration:.1f}s")