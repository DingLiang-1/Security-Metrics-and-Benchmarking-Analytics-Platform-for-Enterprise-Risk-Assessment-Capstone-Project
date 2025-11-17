from fastapi import APIRouter, HTTPException, Depends, Response
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from pydantic import BaseModel
from datetime import datetime, timezone


from app.database import db  
from app.auth.services import (
    create_jwt_token, decode_token,
    verify_password, hash_password, create_refresh_token
)
from app.auth.middleware import get_current_user

from fastapi import BackgroundTasks, Request
import os, time, hashlib

from app.auth.reset_utils import generate_raw_token, sha256_hex, expires_at
from app.auth.mailer import send_reset_email
from app.auth.password_policy import validate_password_strength



router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

COOKIE_NAME = "refresh_token"
COOKIE_SECURE = os.getenv("ENV") == "PRODUCTION"     
COOKIE_SAMESITE = "lax"                               
COOKIE_PATH = "/auth" 

@router.get("/health_check")
async def health_check():
    return {"status": "ok"}

@router.post("/login")
async def login(response: Response, form_data: OAuth2PasswordRequestForm = Depends()):
    user = db.find_one({"user_id": form_data.username}, "users")
    if not user or not verify_password(form_data.password, user.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    status = (user.get("status") or "active").lower()
    if status != "active":
        raise HTTPException(status_code=403, detail=f"Account not active (status: {status}).")
    
    tv = int(user.get("token_version", 0))
    token = create_jwt_token(user_id=form_data.username, token_version=tv)
    refresh = create_refresh_token(user_id=form_data.username, token_version=tv)
    
    """
    token = create_jwt_token(user_id='dbs', token_version=0)
    refresh = create_refresh_token(user_id='dbs', token_version=0)
    """

    response.set_cookie(
        key=COOKIE_NAME,
        value=refresh,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        path=COOKIE_PATH,
        max_age=14*24*60*60,
    )

    return {"jwtToken": token} 


@router.get("/token/validate")
async def validate_token(token: str = Depends(oauth2_scheme)):
    """
    Validate token (for frontend keep-alive).
    """
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return {"status": "valid", "sub": payload.get("sub"), "exp": payload.get("exp")}

class PasswordResetRequest(BaseModel):
    password: str

@router.put("/{user_id}/password")
async def reset_password(
    user_id: str,
    body: PasswordResetRequest,
    current_user = Depends(get_current_user),
):
    if current_user.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="You can only change your own password.")

    user = db.find_one({"user_id": user_id}, "users")
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    validate_password_strength(
        body.password,
        user_identifiers=[user.get("user_id"), user.get("email")]
    )

    new_hash = hash_password(body.password)
    current_ver = int(user.get("token_version", 0))

    db.find_one_and_update(
        {"user_id": user_id},
        {"$set": {"password_hash": new_hash, "token_version": current_ver + 1}},
        "users"
    )
    return {"message": "Password updated"}

class ForgotPasswordBody(BaseModel):
    email: str

class ResetWithTokenBody(BaseModel):
    token: str
    new_password: str
@router.post("/request-password-reset")
async def request_password_reset(body: ForgotPasswordBody, request: Request, bg: BackgroundTasks):
    email = body.email.strip().lower()
    user = db.find_one({"email": email}, "users")

    if user:
        raw = generate_raw_token()
        token_hash = sha256_hex(raw)

        db.find_one_and_update(
            {"_id": user["_id"]},
            {"$set": {
                "reset_password": {
                    "token_hash": token_hash,
                    "expires_at": expires_at(45),
                    "used": False
                }
            }},
            "users"
        )

        frontend_base = os.getenv("FRONTEND_BASE_URL", "http://localhost:3000")
        reset_url = f"{frontend_base}/reset-password?token={raw}"

        bg.add_task(send_reset_email, to_email=email, reset_url=reset_url)

    return {"message": "If an account exists for that email, a reset link has been sent."}

@router.post("/reset-password")
async def reset_password_with_token(body: ResetWithTokenBody):
    token_hash = hashlib.sha256(body.token.encode()).hexdigest()
    now = int(time.time())

    user = db.find_one(
        {
            "reset_password.token_hash": token_hash,
            "reset_password.used": False,
            "reset_password.expires_at": {"$gt": now}
        },
        "users"
    )

    if not user:
        raise HTTPException(status_code=400, detail="Invalid or expired token")

    validate_password_strength(
        body.new_password,
        user_identifiers=[user.get("user_id"), user.get("email")]
    )

    new_hash = hash_password(body.new_password)
    current_ver = int(user.get("token_version", 0))

    db.find_one_and_update(
        {"_id": user["_id"]},
        {
            "$set": {"password_hash": new_hash, "token_version": current_ver + 1},
            "$unset": {"reset_password": ""}  # clears the reset bundle
        },
        "users"
    )

    return {"message": "Password has been reset successfully."}


@router.post("/refresh")
async def refresh_token(request: Request, response: Response):
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=401, detail="No refresh cookie")

    payload = decode_token(token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    user_id = payload.get("sub")
    tv = int(payload.get("tv", 0))

    user = db.find_one({"user_id": user_id}, "users")
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    if int(user.get("token_version", 0)) != tv:
        raise HTTPException(status_code=401, detail="Refresh revoked")

    new_refresh = create_refresh_token(user_id=user_id, token_version=tv)
    response.set_cookie(
        key=COOKIE_NAME,
        value=new_refresh,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        path=COOKIE_PATH,
        max_age=14*24*60*60,
    )

    new_access = create_jwt_token(user_id=user_id, token_version=tv)
    return {"accessToken": new_access}

@router.post("/logout")
async def logout(response: Response):
    # clear refresh cookie
    response.delete_cookie(key=COOKIE_NAME, path=COOKIE_PATH)
    return {"message": "Logged out"}

