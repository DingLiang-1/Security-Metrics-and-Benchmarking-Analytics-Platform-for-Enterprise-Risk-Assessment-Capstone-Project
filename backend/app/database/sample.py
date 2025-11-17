import os
import json
import pandas as pd
from dotenv import load_dotenv
from datetime import datetime
from app.database import db

load_dotenv()

# Ingest CSV files and push to Firestore
def ingest_metric_data() :
    # Iterate over all CSVs in the folder
    for file_name in os.listdir("data"):
        if file_name.endswith(".csv") and 'metric' in file_name.lower() :
            print(f"Processing file: {file_name}")

            # Read CSV into DataFrame
            file_path = os.path.join("data", file_name)
            df_metric = pd.read_csv(file_path, header=None).drop(index=0)

            bank = file_name.split("_")[0]
            print(f'Proccessing {bank}')

            collection = file_name.split(".csv")[0].removeprefix(f'{bank}_')
            print(f'Proccessing {collection}')

            columns = ['year_month', 'mean_time_to_patch', 'patch_compliance_rate', 'mean_time_to_detect', 'mean_time_to_contain', 'mean_time_to_resolve', 'no_security_incident', 'system_availability', 'phishing_simulation_click_rate', 'training_completion_rate']
            df_metric.columns = columns

            # Convert all columns except the first (index 0) to float
            df_metric.iloc[:, 1:] = df_metric.iloc[:, 1:].astype(float)

            ingestion_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            metrics_data = []
            for _, row in df_metric.iterrows():

                # Check if organisation exist
                org = db.find_one({"organisation": bank}, collection)

                if org : 
                    # check if year_month exist 
                    existing_record = db.find_one(
                        {
                            "organisation": bank, 
                            "metrics": {
                                "$elemMatch": {
                                    "year_month": row['year_month'] 
                                }
                            }
                        }, collection)

                    if existing_record :
                       
                        previous_ingestion_date = existing_record['metric'][0]['latest_ingestion_date']
                        previous_data = existing_record['metric'][0]['data']
      
                        db.find_one_and_update(
                            {
                                "organisation": bank,  # Match the document by bank
                                "metrics.year_month": row['year_month']   # Match the year_month inside the metrics array
                            },
                            {
                                "$set": {
                                    "metrics.$.latest_ingestion_date": ingestion_datetime,  # Update the latest_ingestion_date
                                    "metrics.$.data": row.drop('year_month').to_dict(),  # Update the data field
                                },
                                "$push": {
                                    "metrics.$.past_ingestions": {
                                        'ingestion_date' : previous_ingestion_date,
                                        'data' : previous_data
                                    }  
                                }
                            },
                            collection
                        )

                    else :
                        metrics_doc = {
                            "year_month": row['year_month'],
                            "latest_ingestion_date": ingestion_datetime,
                            "data": row.drop('year_month').to_dict(),
                            "past_ingestions": []
                        }
                        db.find_one_and_update({"organisation": bank}, {"$push": {"metrics": metrics_doc}}, collection)


                else :
                    metrics_doc = {
                        "year_month": row['year_month'],
                        "latest_ingestion_date": ingestion_datetime,
                        "data": row.drop('year_month').to_dict(),
                        "past_ingestions": []
                    }
                    db.insert_one({"organisation": bank, "metrics" : [metrics_doc]}, collection)
    
    
            print(f"Successfully ingested {file_name} into {collection}")




