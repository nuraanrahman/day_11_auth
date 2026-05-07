from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt

from app.core.config import get_settings


def hash_password(plain_password: str) -> str:
    """
    Turn a plain-text password into a bcrypt hash.
    The hash looks like: $2b$12$... and is safe to store in a database.
    We NEVER store the original password.

    bcrypt.gensalt() picks a random salt each time, so two users with the
    same password will have completely different hashes.
    """
    password_bytes = plain_password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed_bytes = bcrypt.hashpw(password_bytes, salt)
    # Store as a string — bcrypt hashes are ASCII-safe
    return hashed_bytes.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Check whether a plain-text password matches the stored bcrypt hash.
    bcrypt extracts the salt from the hash automatically — we don't need to track it.
    """
    password_bytes = plain_password.encode("utf-8")
    hashed_bytes = hashed_password.encode("utf-8")
    return bcrypt.checkpw(password_bytes, hashed_bytes)


def create_access_token(data: dict, expires_delta: timedelta) -> str:
    """
    Build a signed JWT token that encodes the given data payload.

    The token contains:
      - all fields in `data` (e.g. {"sub": "user@example.com"})
      - an "exp" field (expiry timestamp) added automatically

    Anyone can READ the payload — it's base64, not encrypted.
    But only the server can VERIFY it, because only the server knows the secret key.
    """
    settings = get_settings()

    # Copy the data so we don't mutate the caller's dict
    payload = data.copy()

    # Calculate when this token stops being valid
    expire_time = datetime.now(timezone.utc) + expires_delta
    payload["exp"] = expire_time

    # Sign and encode the token using HS256 (HMAC + SHA-256)
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token


def decode_access_token(token: str) -> dict:
    """
    Verify the token's signature and return the payload as a dict.

    Raises jose.JWTError if:
      - the signature doesn't match (tampered token)
      - the token has expired
      - the token is malformed

    The caller should catch JWTError and return a 401.
    """
    settings = get_settings()

    # jwt.decode also checks the "exp" field and raises if the token has expired
    payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    return payload
