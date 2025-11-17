from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from .metric_components_service import get_compare_payload, get_peer_table
from .constants import METRIC_INFO
from app.auth.middleware import get_current_user  

router = APIRouter()

# Fetches data for bank's + industry's historical and forecasted data
# Forecasted data are what's computed before (saved in database), instead of rerunning the models everytime
@router.get("/compare")
def compare_metric(
    metric: str = Query(...),
    current_user = Depends(get_current_user), 
):
    user_id = current_user["user_id"]
    return get_compare_payload(user_id, metric)

# Fetches data for company's metric vs industry average for latest month
@router.get("/peer-table")
def peer_comparison(
    current_user = Depends(get_current_user), 
):
    user_id = current_user["user_id"]
    return get_peer_table(user_id)

# Returns all metric information (key: metric name with underscores, value: readable form + definition)
@router.get("/metric-info")
def list_metric_info():
    # Public metadata endpoint (can be left unprotected)
    return {"metric_info": METRIC_INFO}
