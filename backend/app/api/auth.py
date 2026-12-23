
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.config import settings
from app.schemas.auth import RegisterRequest, LoginRequest, UserResponse
from app.repositories.users import create_user, get_user_by_email
from app.repositories.sessions import create_session, delete_session
from app.security import (
    hash_password,
    verify_password,
    create_session_token,
    hash_session_token,
    get_current_user
)


router = APIRouter(prefix="/api", tags=["Authentication"])


def public_user(user):
    """
    Convert a MongoDB user document into safe public data.
    """

    created_at = user["createdAt"]

    return {
        "id": str(user["_id"]),
        "fullName": user["fullName"],
        "email": user["email"],
        "createdAt": created_at.isoformat()
    }


def set_session_cookie(response: Response, token: str):
    """
    Send the session token through a secure browser cookie.
    """

    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_ttl_days * 24 * 60 * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/"
    )


# REGISTER
@router.post(
    "/auth/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
async def register(
    data: RegisterRequest,
    request: Request,
    response: Response
):

    db = request.app.state.db

    email = str(data.email).strip().lower()

    # Check whether email is already registered
    existing_user = await get_user_by_email(db, email)

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email is already registered"
        )

    # Hash the password before storing it
    password_hash = hash_password(data.password)

    # Create the user in MongoDB
    user = await create_user(
        db=db,
        full_name=data.fullName.strip(),
        email=email,
        password_hash=password_hash
    )

    # Handle duplicate email safely, including concurrent requests
    if user is None:
        raise HTTPException(
            status_code=409,
            detail="Email is already registered"
        )

    # Create a login session after successful registration
    token = create_session_token()
    token_digest = hash_session_token(token)

    await create_session(
        db=db,
        user_id=user["_id"],
        token_digest=token_digest,
        ttl_days=settings.session_ttl_days
    )

    set_session_cookie(response, token)

    return public_user(user)


# LOGIN
@router.post(
    "/auth/login",
    response_model=UserResponse
)
async def login(
    data: LoginRequest,
    request: Request,
    response: Response
):

    db = request.app.state.db

    email = str(data.email).strip().lower()

    user = await get_user_by_email(db, email)

    # Use the same message for an unknown email or wrong password
    if not user or not verify_password(
        data.password,
        user["passwordHash"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    # Generate a new session
    token = create_session_token()
    token_digest = hash_session_token(token)

    await create_session(
        db=db,
        user_id=user["_id"],
        token_digest=token_digest,
        ttl_days=settings.session_ttl_days
    )

    set_session_cookie(response, token)

    return public_user(user)


# LOGOUT
@router.post("/auth/logout", status_code=204)
async def logout(
    request: Request,
    response: Response
):

    token = request.cookies.get(settings.session_cookie_name)

    if token:
        token_digest = hash_session_token(token)

        await delete_session(
            request.app.state.db,
            token_digest
        )

    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax"
    )

    return response


# GET CURRENT LOGGED-IN USER
@router.get(
    "/me",
    response_model=UserResponse
)
async def get_me(
    user=Depends(get_current_user)
):

    return public_user(user)
