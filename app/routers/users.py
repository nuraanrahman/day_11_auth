from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.dependencies import get_current_user
from app.services.user_service import User

router = APIRouter(prefix="/users", tags=["users"])


class MeResponse(BaseModel):
    """
    What we send back for GET /me.
    Note: hashed_password is intentionally excluded — never send it to the client.
    """
    id: str
    email: str
    created_at: str  # ISO 8601 string, easier to handle in frontends than datetime


@router.get("/me", response_model=MeResponse)
def get_me(current_user: User = Depends(get_current_user)) -> MeResponse:
    """
    Return the profile of the currently logged-in user.

    The token itself tells us who the user is — no user ID needed in the URL.
    This pattern ("who am I?") is standard in any token-based auth system.
    """
    return MeResponse(
        id=current_user.id,
        email=current_user.email,
        created_at=current_user.created_at.isoformat(),
    )
