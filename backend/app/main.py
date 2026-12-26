from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pymongo import AsyncMongoClient

from app.config import settings
from app.api.auth import router as auth_router
from app.api.documents import router as documents_router


@asynccontextmanager
async def lifespan(app: FastAPI):

    client = AsyncMongoClient(
        settings.mongodb_uri,
        serverSelectionTimeoutMS=5000
    )

    try:
        # Check MongoDB connection.
        await client.admin.command("ping")

        app.state.mongo_client = client
        app.state.db = client[settings.database_name]

        # Create indexes.
        await app.state.db.users.create_index(
            "emailNormalized",
            unique=True
        )

        await app.state.db.sessions.create_index(
            "tokenDigest",
            unique=True
        )

        await app.state.db.sessions.create_index(
            "expiresAt",
            expireAfterSeconds=0
        )

        await app.state.db.documents.create_index(
        [("userId", 1), ("createdAt", -1)]
        )


        print("MongoDB connected successfully!")
        print("Database indexes created successfully!")

        yield

    finally:
        await client.close()
        print("MongoDB connection closed.")


app = FastAPI(
    title=settings.app_name,
    description="AI-powered Academic Learning Assistant",
    version="1.0.0",
    lifespan=lifespan
)


# Frontend-backend communication.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Register authentication routes.
app.include_router(auth_router)
app.include_router(documents_router)


@app.get("/")
async def root():

    return {
        "message": "Welcome to EduMind AI Backend"
    }


@app.get("/health")
async def health_check():

    return {
        "status": "ok",
        "message": "EduMind AI server is running"
    }


@app.get("/health/db")
async def database_health(request: Request):

    try:
        await request.app.state.db.command("ping")

        return {
            "status": "ok",
            "database": settings.database_name,
            "message": "MongoDB connection is working"
        }

    except Exception:

        raise HTTPException(
            status_code=503,
            detail="Database connection is unavailable"
        )