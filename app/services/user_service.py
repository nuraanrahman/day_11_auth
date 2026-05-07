import uuid
from datetime import datetime, timezone

from pydantic import BaseModel

from app.core.security import hash_password, verify_password


class User(BaseModel):
    """
    Represents one registered user.
    The hashed_password field stores the bcrypt hash — NEVER the raw password.
    """
    id: str
    email: str
    hashed_password: str
    created_at: datetime


# In-memory "database" — keyed by email address for fast lookup.
# NOTE: This resets every time the server restarts.
# In production this would be a PostgreSQL table. We'll swap tomorrow.
users_db: dict[str, User] = {}


def create_user(email: str, plain_password: str) -> User:
    """
    Register a new user. Hashes the password before storing it.
    Returns the created User object.
    Does NOT check for duplicates — the caller is responsible for that.
    """
    new_user = User(
        id=str(uuid.uuid4()),
        email=email,
        hashed_password=hash_password(plain_password),
        created_at=datetime.now(timezone.utc),
    )
    users_db[email] = new_user
    return new_user


def get_user(email: str) -> User | None:
    """
    Look up a user by email. Returns None if not found.
    """
    return users_db.get(email)


def authenticate_user(email: str, plain_password: str) -> User | None:
    """
    Verify the email exists and the password is correct.
    Returns the User if credentials are valid, or None if not.

    We always call verify_password even when the user doesn't exist.
    This prevents timing attacks that could reveal which emails are registered.
    """
    user = get_user(email)

    if user is None:
        # Run a dummy hash check so the response time looks the same as a
        # failed password check — prevents attackers from guessing valid emails
        # by measuring how long the response takes.
        hash_password("dummy_to_prevent_timing_attack")
        return None

    # verify_password compares the plain text against the stored bcrypt hash
    password_is_correct = verify_password(plain_password, user.hashed_password)
    if not password_is_correct:
        return None

    return user
