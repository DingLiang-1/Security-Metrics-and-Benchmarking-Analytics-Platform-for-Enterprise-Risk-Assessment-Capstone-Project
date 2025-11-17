from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from datetime import datetime, timezone, timedelta
from app.database import db
from app.auth.middleware import get_current_user 


router = APIRouter(prefix="/calculation-status")

SGT = timezone(timedelta(hours=8))

@router.get("/status/{component}")
def get_calculation_status(component: str, current_user = Depends(get_current_user)):
    """Return the calculation status for a given component."""
    
    try :
        user_id = current_user["user_id"]

        # only project the relevant calculation status
        calculation_status_record = db.find_one(
            {"user_id": user_id},
            "component_calculation_status",
            projection={
                "_id": 0,
                component : 1,
            },
            sort=[('_id', -1)]
        )

        # likely to be first login with no dataset, hence we set a default
        if not calculation_status_record:
            return {
                "component": component,
                "is_calculating": False,
                "last_calculated": None,
            }

            
        if component not in calculation_status_record:
            return {
                "component": component,
                "is_calculating": False,
                "last_calculated": None,
            }

        return {
                "component": component,
                "is_calculating": calculation_status_record[component]["is_calculating"],
                "last_calculated": calculation_status_record[component]["last_calculated"].astimezone(SGT).isoformat(), # convert to SGT time
            }
    except Exception as e :
        raise HTTPException(status_code=404, detail=f"An Error Occurred When fetching Calculation Status for {component}.")



