import logging
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.security import create_access_token
from app.services.user_service import authenticate_user, create_user, get_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


# --- Request / Response shapes ---

class RegisterRequest(BaseModel):
    email: str
    password: str


class RegisterResponse(BaseModel):
    id: str
    email: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int  # seconds until the token expires


# --- Endpoints ---

@router.post("/register", response_model=RegisterResponse, status_code=201)
def register(body: RegisterRequest):
    """
    Create a new account.

    Steps:
      1. Check the email isn't already taken.
      2. Hash the password and save the user.
      3. Return the new user's id and email (no token yet — they must log in separately).
    """
    # Block duplicate registrations
    if get_user(body.email) is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"An account with email '{body.email}' already exists.",
        )

    new_user = create_user(email=body.email, plain_password=body.password)

    logger.info("user_registered", extra={
        "event": "user_registered",
        "user_id": new_user.id,
        "email": new_user.email,
    })

    return RegisterResponse(id=new_user.id, email=new_user.email)


@router.post("/login", response_model=TokenResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Exchange email + password for a JWT access token.

    Uses OAuth2PasswordRequestForm so Swagger UI's "Authorize" button works.
    The form sends `username` (not `email`) — that's the OAuth2 standard field name.
    We treat it as the email address.

    Steps:
      1. Look up the user and verify the password.
      2. Create a signed JWT that expires in ACCESS_TOKEN_EXPIRE_MINUTES minutes.
      3. Return the token so the client can include it in future requests.
    """
    # form_data.username is the email (OAuth2 spec uses "username" as the field name)
    user = authenticate_user(email=form_data.username, plain_password=form_data.password)

    if user is None:
        # Use the same error message for wrong email AND wrong password.
        # Separate messages like "user not found" vs "wrong password" would help attackers.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    settings = get_settings()
    expire_minutes = settings.access_token_expire_minutes

    # "sub" (subject) is the standard JWT claim for who the token is about.
    # We use the email because it's the key in our users_db.
    token = create_access_token(
        data={"sub": user.email},
        expires_delta=timedelta(minutes=expire_minutes),
    )

    logger.info("user_logged_in", extra={
        "event": "user_logged_in",
        "user_id": user.id,
        "email": user.email,
    })

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expire_minutes * 60,  # convert minutes to seconds for the client
    )
