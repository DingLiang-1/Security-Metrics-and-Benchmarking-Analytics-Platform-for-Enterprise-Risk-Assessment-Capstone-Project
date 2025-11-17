import re
from fastapi import HTTPException

COMMON_PASSWORDS = {
    "password",
    "123456",
    "123456789",
    "qwerty",
    "111111",
    "abc123",
    "password1",
}

def validate_password_strength(password: str, user_identifiers: list[str] | None = None) -> None:
    """
    Raises HTTPException(400) if the password is weak.
    """
    errors: list[str] = []

    # Length
    if len(password) < 12:
        errors.append("Password must be at least 12 characters long.")

    # Character types
    if not re.search(r"[A-Z]", password):
        errors.append("Password must contain at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        errors.append("Password must contain at least one lowercase letter.")
    if not re.search(r"[0-9]", password):
        errors.append("Password must contain at least one digit.")
    if not re.search(r"[^\w\s]", password):  # symbol
        errors.append("Password must contain at least one symbol (e.g. !@#$%).")

    # No spaces
    if re.search(r"\s", password):
        errors.append("Password must not contain spaces.")

    # Very common passwords
    if password.lower() in COMMON_PASSWORDS:
        errors.append("Password is too common. Please choose something more unique.")

    # Don’t contain user identifiers
    if user_identifiers:
        lowered_pw = password.lower()
        for ident in user_identifiers:
            if not ident:
                continue
            ident = str(ident).lower()
            if ident and ident in lowered_pw:
                errors.append("Password must not contain your username or email.")
                break

    if errors:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "weak_password",
                "errors": errors,
            },
        )
