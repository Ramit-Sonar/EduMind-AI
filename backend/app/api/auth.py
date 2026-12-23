from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response,
    status
)

from app.config import settings

from app.schemas.auth import (
    RegisterRequest,
    LoginRequest
)

from app.repositories.users import (
    create_user,
    get_user_by_email
)

from app.repositories.sessions import (
    create_session,
    delete_session
)

from app.security import (
    hash_password,
    verify_password,
    create_session_token,
    hash_session_token,
    get_current_user
)


router = APIRouter(
    prefix="/api",
    tags=["Authentication"]
)


# Convert MongoDB user document into public response.

def public_user(user):

    return {
        "id": str(user["_id"]),
        "fullName": user["fullName"],
        "email": user["email"],
        "createdAt": user["createdAt"].isoformat()
    }


# Set HTTP-only session cookie.

def set_session_cookie(response: Response, token: str):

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

@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
async def register(
    data: RegisterRequest,
    request: Request,
    response: Response
):

    db = request.app.state.db

    normalized_email = data.email.strip().lower()

    existing_user = await get_user_by_email(
        db,
        normalized_email
    )

    if existing_user:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered"
        )

    password_hash = hash_password(data.password)

    user = await create_user(
        db,
        data.fullName,
        normalized_email,
        password_hash
    )

    if not user:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered"
        )

    token = create_session_token()

    token_digest = hash_session_token(token)

    await create_session(
        db,
        user["_id"],
        token_digest,
        settings.session_ttl_days
    )

    set_session_cookie(response, token)

    return {
        "message": "Registration successful",
        "user": public_user(user)
    }


# LOGIN

@router.post("/auth/login")
async def login(
    data: LoginRequest,
    request: Request,
    response: Response
):

    db = request.app.state.db

    user = await get_user_by_email(
        db,
        data.email
    )

    if not user or not verify_password(
        data.password,
        user["passwordHash"]
    ):

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    token = create_session_token()

    token_digest = hash_session_token(token)

    await create_session(
        db,
        user["_id"],
        token_digest,
        settings.session_ttl_days
    )

    set_session_cookie(response, token)

    return {
        "message": "Login successful",
        "user": public_user(user)
    }


# LOGOUT

@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request
):

    token = request.cookies.get(
        settings.session_cookie_name
    )

    if token:

        token_digest = hash_session_token(token)

        await delete_session(
            request.app.state.db,
            token_digest
        )

    response = Response(status_code=status.HTTP_204_NO_CONTENT)

    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax"
    )

    return response


# CURRENT USER

@router.get("/me")
async def get_me(
    user=Depends(get_current_user)
):

    return {
        "user": public_user(user)
    }