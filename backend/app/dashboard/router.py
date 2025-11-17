from fastapi import APIRouter

router = APIRouter()

# Define a route for health check
@router.get("/health_check")
async def health_check():
    return {"status": "ok"}