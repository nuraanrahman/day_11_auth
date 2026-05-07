from functools import lru_cache

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError

from app.core.config import get_settings
from app.core.security import decode_access_token
from app.providers.openai_provider import OpenAIProvider
from app.services.chat_service import ChatService
from app.services.circuit_breaker import CircuitBreaker
from app.services.cost_tracker import CostTracker
from app.services.user_service import User, get_user

# This tells FastAPI where clients can get a token (used in Swagger UI).
# When a request comes in, FastAPI reads the "Authorization: Bearer <token>" header
# and passes just the token string to any function that depends on oauth2_scheme.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    """
    FastAPI dependency that extracts and validates the JWT from the request.

    How it works step by step:
      1. FastAPI pulls the token from the Authorization header automatically.
      2. We decode + verify the token's signature and expiry.
      3. We extract the email from the "sub" (subject) claim.
      4. We look the user up in our in-memory store.
      5. If anything goes wrong, we raise 401 Unauthorized.

    Any route that includes `current_user: User = Depends(get_current_user)`
    will automatically be protected — no extra code needed in the route itself.
    """
    # We'll return this same 401 for every failure so we don't leak information
    # about whether the token was expired, tampered, or just missing a user.
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials. Please log in again.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Step 1: Verify the token's signature and decode the payload
    try:
        payload = decode_access_token(token)
    except JWTError:
        # Covers: expired tokens, bad signature, malformed tokens
        raise credentials_error

    # Step 2: Pull the email out of the "sub" (subject) claim
    email: str | None = payload.get("sub")
    if email is None:
        raise credentials_error

    # Step 3: Confirm the user still exists in our store
    # (In production: check the database; user might have been deleted.)
    user = get_user(email)
    if user is None:
        raise credentials_error

    return user


# --- Service dependencies (unchanged from Day 10) ---

@lru_cache
def get_llm_provider() -> OpenAIProvider:
    settings = get_settings()
    return OpenAIProvider(api_key=settings.openai_api_key, model=settings.default_model)


@lru_cache
def get_chat_service() -> ChatService:
    return ChatService()


@lru_cache
def get_cost_tracker() -> CostTracker:
    return CostTracker()


@lru_cache
def get_circuit_breaker() -> CircuitBreaker:
    return CircuitBreaker(failure_threshold=5, recovery_timeout=60)
