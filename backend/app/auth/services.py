# services.py
import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
from config import JWT_SECRET_KEY, ALGORITHM, TOKEN_EXPIRY_MINUTES, REFRESH_TTL_DAYS

def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False

def create_jwt_token(user_id: str, token_version: int) -> str:
    now = datetime.now(timezone.utc)
    exp_at = now + timedelta(minutes=TOKEN_EXPIRY_MINUTES)
    payload = {
        "sub": user_id,
        "tv": int(token_version),
        "iat": int(now.timestamp()),
        "exp": int(exp_at.timestamp()),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=ALGORITHM)

def create_refresh_token(*, user_id: str, token_version: int) -> str:
    exp = datetime.now(timezone.utc) + timedelta(days=REFRESH_TTL_DAYS)
    payload = {"sub": user_id, "tv": token_version, "exp": exp, "type": "refresh"}
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str):
    try:
        return jwt.decode(token, JWT_SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None
