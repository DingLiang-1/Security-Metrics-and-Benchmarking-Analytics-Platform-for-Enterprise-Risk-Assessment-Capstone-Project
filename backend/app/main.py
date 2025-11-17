import os
import logging
import sys

from dotenv import load_dotenv

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from config import FRONTEND_BASE_URL

# routes and api for auth related fucntionality
from app.auth.router import router as auth_router

# routes and api for dashboard related fucntionality
from app.dashboard.router import router as dashboard_router

# routes and api for metric calculator 
from app.metric_calculator.router import router as metric_calculator_router

# routes and api for graph related functionality
from app.vulnerability_asset_summary.router import router as vulnerability_asset_summary_router
from app.vulnerability_risk_assessment.router import router as vulnerability_risk_assessment_router

# routes and api for file upload functionality
from app.file_upload.router import router as file_upload_router

from app.security_score.router import router as security_score_router

from app.calculation_status.router import router as calculation_status_router


# logging for debugging
logging.basicConfig(
    level=logging.INFO, 
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stdout
)

logger = logging.getLogger(__name__)
logger.info("Gamurai Cybersecurity Posturing Dashboard Backend")

load_dotenv()
env = os.getenv("ENV")

# handle enviroment, production/developlment
if env == "PRODUCTION":
    logging.info("Production Environment")
    app = FastAPI(
        root_path='/gamurai/cybersecurity_posturing',
        root_path_in_servers=True
    )
    logging.info("initialised fastapi app in production environment")
else:
    logging.info("Development Environment")
    app = FastAPI()
    logging.info("initialised fastapi app in development environment")

# allow cross origin for all sources for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_BASE_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(auth_router, prefix="/auth")
app.include_router(dashboard_router, prefix="/dashboard")
app.include_router(metric_calculator_router, prefix="/metric-calculator")
app.include_router(vulnerability_asset_summary_router, prefix="/vulnerability-asset-summary")
app.include_router(file_upload_router, prefix="/file-upload")
app.include_router(security_score_router) 
app.include_router(vulnerability_risk_assessment_router, prefix="/vulnerability-risk-assessment")
app.include_router(calculation_status_router)

@app.get("/", response_class=HTMLResponse)
async def index():
    # Index page with HTML
    return """
        <html> 
            <body>
                <h1>Gamurai </h1>
            </body>
        </html>
    """