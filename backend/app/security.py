import hashlib
import secrets

from fastapi import Request, HTTPException, status
from pwdlib import PasswordHash

from app.config import settings
from app.repositories.sessions import get_session
from app.repositories.users import get_user_by_id


password_hasher = PasswordHash.recommended()


# Password security

def hash_password(password: str) -> str:

    return password_hasher.hash(password)


def verify_password(
    password: str,
    password_hash: str
) -> bool:

    return password_hasher.verify(
        password,
        password_hash
    )


# Session token generation

def create_session_token() -> str:

    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


# Get currently authenticated user

async def get_current_user(request: Request):

    token = request.cookies.get(
        settings.session_cookie_name
    )

    if not token:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )

    token_digest = hash_session_token(token)

    db = request.app.state.db

    session = await get_session(
        db,
        token_digest
    )

    if not session:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session"
        )

    user = await get_user_by_id(
        db,
        str(session["userId"])
    )

    if not user:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found"
        )

    return user