# File upload API routes
from fastapi import APIRouter, UploadFile, File, Form, Request, Response, BackgroundTasks, Depends
from fastapi.responses import JSONResponse
from starlette import status
from datetime import datetime
import json
from app.file_upload.services.metrics_service import upload_metrics
from app.file_upload.services.vulnerabilities_service import upload_vulnerabilities
from app.file_upload.services.network_service import temp_upload_network, upload_network
from app.vulnerability_risk_assessment.services.vulnerability_risk_assessment_service import enrich_and_calculate_risk_score_on_file_upload
from app.file_upload.constants import ALLOWED_MIME_BY_EXT
from app.auth.middleware import get_current_user

router = APIRouter()

# -- Upload metrics dataset (protected)
@router.post("/metrics", status_code=status.HTTP_201_CREATED)
async def metrics_upload(
    file: UploadFile = File(...),
    overwrite: bool = False,
    confirm: bool = False,
    current_user = Depends(get_current_user),    
    background_tasks: BackgroundTasks = None,  
):
    user_id = current_user["user_id"]

    # Upload and process metrics file
    result = await upload_metrics(file, overwrite, confirm, user_id, background_tasks)

    return result



# -- Upload vulnerabilities dataset (protected)
@router.post("/vulnerabilities", status_code=status.HTTP_201_CREATED)
async def vulnerabilities_upload(
    background_tasks: BackgroundTasks,             # <-- special param: no default
    file: UploadFile = File(...),
    current_user = Depends(get_current_user),      # <-- get user from token (Route A)
):
    user_id = current_user["user_id"]

    # 1) store raw and get upload_id
    result = await upload_vulnerabilities(file, user_id=user_id)  # {"upload_id": "...", ...}
    upload_id = result["upload_id"]

    # 2) fire-and-forget enrichment for that upload_id
    background_tasks.add_task(enrich_and_calculate_risk_score_on_file_upload, user_id, upload_id, False)

    # 3) return upload result immediately
    return result


# handles temporary upload of the individual files in the 5 steps of network (protected)
@router.post("/network-step", status_code=status.HTTP_201_CREATED)
async def temp_network_upload(
    request: Request,
    file: UploadFile = File(...),
    current_user = Depends(get_current_user),
):
    # (Batch cookie still used inside service)
    return await temp_upload_network(request, file)



# handles upload for network (protected)
@router.post("/network-commit", status_code=status.HTTP_200_OK)
async def commit_network_upload(request: Request, 
                                current_user = Depends(get_current_user),
                                background_tasks: BackgroundTasks = None,
                            ):
    
    user_id = current_user["user_id"]
    result = await upload_network(request, user_id=user_id)
    upload_id = result["upload_id"]

    # 2) fire-and-forget enrichment for that upload_id
    if background_tasks is not None:
        background_tasks.add_task(enrich_and_calculate_risk_score_on_file_upload, user_id, upload_id, True)
    
    # 3) send response + clear the staging cookie
    resp = JSONResponse(result, status_code=status.HTTP_201_CREATED)
    resp.delete_cookie("network_batch")
    return resp


# -- Provide allowable types for frontend (public)
@router.get("/allowed-types")
async def get_allowed_types():
    return {
        "extensions": list(ALLOWED_MIME_BY_EXT.keys()),
        "mime_types": list({m for s in ALLOWED_MIME_BY_EXT.values() for m in s}),
    }



# -- Provide upload process for network (protected)
@router.get("/network-progress", status_code=status.HTTP_200_OK)
async def get_network_progress(
    request: Request,
    current_user = Depends(get_current_user),
):
    from .services.network_service import STAGING_ROOT  # avoid circular import

    bid = request.cookies.get("network_batch")
    if not bid:
        return {"active": False, "message": "No active batch found."}

    staging_dir = STAGING_ROOT / bid
    if not staging_dir.exists():
        return {"active": False, "message": "Batch expired or cleaned up."}

    steps = [
        "assets",
        "asset_functional_dependencies",
        "components",
        "component_functional_dependencies",
        "vulnerabilities",
    ]

    uploaded = [
        s for s in steps
        if (staging_dir / f"{s}.csv").exists() or (staging_dir / f"{s}.xlsx").exists()
    ]
    next_expected = next((s for s in steps if s not in uploaded), None)

    return {
        "active": True,
        "batch_id": bid,
        "uploaded_steps": uploaded,
        "next_expected": next_expected,
        "total_steps": len(steps),
        "completed": len(uploaded),
    }



# resets cookie when page refresh (protected)
@router.post("/network-reset", status_code=status.HTTP_200_OK)
async def reset_network_batch(
    response: Response,
    request: Request,
    current_user = Depends(get_current_user),
):
    from .services.network_service import STAGING_ROOT

    bid = request.cookies.get("network_batch")
    if bid:
        import shutil
        staging_dir = STAGING_ROOT / bid
        if staging_dir.exists():
            try:
                shutil.rmtree(staging_dir)
            except Exception as e:
                print(f"Failed to delete batch folder {staging_dir}: {e}")

    response.delete_cookie("network_batch")
    return {"message": "Network upload session reset successfully."}

# for debugging, helper (protected)
@router.get("/network-files", status_code=status.HTTP_200_OK)
async def list_network_files(
    request: Request,
    current_user = Depends(get_current_user),
):
    from .services.network_service import STAGING_ROOT  # avoid circular import

    bid = request.cookies.get("network_batch")
    if not bid:
        return {"active": False, "message": "No active batch found.", "files": []}

    staging_dir = STAGING_ROOT / bid
    if not staging_dir.exists():
        return {"active": False, "message": "Batch expired or cleaned up.", "files": []}

    files = [
        f.name for f in staging_dir.iterdir()
        if f.is_file() and f.suffix in [".csv", ".xlsx"]
    ]

    return {
        "active": True,
        "batch_id": bid,
        "files": files,
        "total_files": len(files),
    }
