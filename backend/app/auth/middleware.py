from fastapi import HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer
from app.auth.services import decode_token
from app.database import db  # <— need DB access to read user's token_version

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

def get_current_user(token: str = Depends(oauth2_scheme)):
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user_id = payload.get("sub")
    token_tv = payload.get("tv", 0)
    
    user = db.find_one({"user_id": user_id}, "users")
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    status = (user.get("status") or "active").lower()
    if status != "active":
        raise HTTPException(status_code=403, detail="Account not active")

    current_tv = int(user.get("token_version", 0))
    if current_tv != int(token_tv):
        raise HTTPException(status_code=401, detail="Token has been revoked")

    return {"user_id": user_id}
