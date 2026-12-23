
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
from pymongo import AsyncMongoClient

from app.config import settings


# Manage database connection during application lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):

    # Create MongoDB client
    client = AsyncMongoClient(
        settings.mongodb_uri,
        serverSelectionTimeoutMS=5000
    )

    try:
        # Check whether MongoDB is reachable
        await client.admin.command("ping")

        # Store client and database in application state
        app.state.mongo_client = client
        app.state.db = client[settings.database_name]

        print("MongoDB connected successfully!")

        yield

    finally:
        # Close database connection when server stops
        await client.close()
        print("MongoDB connection closed.")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    description="AI-powered Academic Learning Assistant",
    version="1.0.0",
    lifespan=lifespan
)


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


# Check MongoDB connection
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
