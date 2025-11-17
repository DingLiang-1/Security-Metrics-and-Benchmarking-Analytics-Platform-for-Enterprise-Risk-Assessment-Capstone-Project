from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from datetime import datetime, timezone, timedelta
from app.database import db

def trigger_start_calculation(component: str, user_id : str) -> None:
    """Set calculation Status to True For metric calculation"""
    
    try :
        # check if document exist
        calculation_status_record = db.find_one(
            {"user_id": user_id},
            "component_calculation_status",
            projection={
                "_id": 0,
                component : 1,
            },
            sort=[('_id', -1)]
        )
        
        # if not exist initialise one
        if not calculation_status_record or (component not in calculation_status_record) :
            db.find_one_and_update(
                {"user_id": user_id},
                {"$set" : 
                    {
                        component : {
                            "is_calculating": False,
                            "last_calculated": None,
                        }
                    }
                },
                "component_calculation_status",
                upsert=True    
            )

        # set is calculating to true
        db.find_one_and_update(
            {"user_id": user_id},
            {"$set": { 
                f"{component}.is_calculating": True
            }
            },
            "component_calculation_status",
            upsert=True    
        )

    except Exception as e :
        raise HTTPException(status_code=404, detail=f"An Error Occurred When Triggering Calculation Status for {component}.")
    

def trigger_end_calculation(component: str, user_id : str) -> None:
    """Set calculation Status to True For metric calculation"""
    
    try :
        # check if document exist
        calculation_status_record = db.find_one(
            {"user_id": user_id},
            "component_calculation_status",
            projection={
                "_id": 0,
                component : 1,
            },
            sort=[('_id', -1)]
        )
        
        # if not exist initialise one (should not be the case as its triggered after start calculation which as this safety featue)
        if not calculation_status_record or (component not in calculation_status_record) :
            db.find_one_and_update(
                {"user_id": user_id},
                {"$set" : 
                    {
                        component : {
                            "is_calculating": False,
                            "last_calculated": None,
                        }
                    }
                },
                "component_calculation_status",
                upsert=True    
            )

        # set is calculating to false and update latest calculation time
        db.find_one_and_update(
            {"user_id": user_id},
            {"$set" : 
                {
                    component : {
                        "is_calculating": False,
                        "last_calculated": datetime.now()
                    }
                }
            },
            "component_calculation_status",
            upsert=True    
        )
    except Exception as e :
        raise HTTPException(status_code=404, detail=f"An Error Occurred When Triggering Calculation Status for {component}.")