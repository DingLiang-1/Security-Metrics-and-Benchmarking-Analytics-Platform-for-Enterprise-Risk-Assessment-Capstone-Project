import secrets, hashlib, time

RESET_TTL_MINUTES = 45  # link validity in minutes

def generate_raw_token() -> str:
    return secrets.token_urlsafe(32)

def sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()

def expires_at(minutes: int = RESET_TTL_MINUTES) -> int:
    return int(time.time()) + minutes * 60
