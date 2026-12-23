
from fastapi import FastAPI

# Create the main FastAPI application
app = FastAPI(
    title="EduMind AI API",
    description="AI-powered Academic Learning Assistant",
    version="1.0.0"
)


# Root endpoint
@app.get("/")
def root():
    return {
        "message": "Welcome to EduMind AI Backend"
    }


# Health-check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "message": "EduMind AI server is running"
    }
