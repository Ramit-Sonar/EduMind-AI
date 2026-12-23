
import hashlib
import secrets

from datetime import datetime, timezone

from fastapi import Request, HTTPException, status
from pwdlib import PasswordHash

from app.config import settings
from app.repositories.sessions import get_session
from app.repositories.users import get_user_by_id


# Recommended Argon2 password hasher
password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """
    Convert a plain password into a secure hash.
    """

    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """
    Check whether a password matches its stored hash.
    """

    return password_hasher.verify(password, password_hash)


def create_session_token() -> str:
    """
    Generate a cryptographically secure random token.
    """

    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    """
    Store only the SHA-256 digest of the session token.
    """

    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def get_current_user(request: Request):
    """
    Authenticate a request using its session cookie.
    """

    token = request.cookies.get(settings.session_cookie_name)

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )

    token_digest = hash_session_token(token)

    db = request.app.state.db

    session = await get_session(db, token_digest)

    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session"
        )

    user = await get_user_by_id(db, str(session["userId"]))

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found"
        )

    return user
