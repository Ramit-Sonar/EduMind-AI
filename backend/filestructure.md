backend/
│
├── app/
│   │
│   ├── main.py
│   │   # Main entry point of FastAPI application.
│   │   # Creates the FastAPI app and registers all API routers.
│   │   # Also configures CORS, startup and shutdown events.
│   │
│   ├── config.py
│   │   # Loads application configuration and environment variables.
│   │   # Contains MongoDB URL, Groq API key, secret settings,
│   │   # file upload limits and other application settings.
│   │
│   ├── db.py
│   │   # Establishes connection with MongoDB.
│   │   # Provides database and collection access to other modules.
│   │
│   ├── security.py
│   │   # Handles application security and authentication.
│   │   # Password hashing and verification.
│   │   # Session creation, validation and logout.
│   │   # Identifies the currently authenticated user.
│   │
│   ├── api/
│   │   # Contains API route handlers.
│   │   # Receives frontend requests and returns API responses.
│   │
│   │   ├── auth.py
│   │   │   # Registration, login and logout API endpoints.
│   │   │
│   │   ├── users.py
│   │   │   # User profile API endpoints.
│   │   │   # Get current user and update profile/preferences.
│   │   │
│   │   ├── documents.py
│   │   │   # PDF-related API endpoints.
│   │   │   # Upload PDF, list uploaded PDFs and delete PDFs.
│   │   │
│   │   ├── videos.py
│   │   │   # YouTube-related API endpoints.
│   │   │   # Process YouTube URLs and list learning videos.
│   │   │
│   │   └── learning.py
│   │       # AI learning API endpoints.
│   │       # Ask questions, generate summaries and create quizzes.
│   │
│   ├── schemas/
│   │   # Defines request and response data structures using Pydantic.
│   │   # Validates incoming data and maintains consistent API responses.
│   │
│   │   ├── auth.py
│   │   │   # Schemas for registration, login and user responses.
│   │   │
│   │   ├── resources.py
│   │   │   # Schemas for PDF and YouTube resource data.
│   │   │   # Defines resource IDs, titles, status, size and other fields.
│   │   │
│   │   └── learning.py
│   │       # Schemas for chat requests/responses,
│   │       # AI summaries, quizzes and source citations.
│   │
│   ├── repositories/
│   │   # Handles communication with MongoDB.
│   │   # Contains database queries and CRUD operations.
│   │
│   │   ├── users.py
│   │   │   # Database operations for users and sessions.
│   │   │   # Create, find and update user records.
│   │   │
│   │   └── resources.py
│   │       # Database operations for learning resources.
│   │       # Create, find, list, update and delete resource records.
│   │
│   ├── services/
│   │   # Contains the main application business logic.
│   │   # Coordinates operations performed by API routes.
│   │
│   │   ├── storage.py
│   │   │   # Handles original PDF file storage.
│   │   │   # Saves, retrieves and deletes private files.
│   │   │
│   │   ├── pdf.py
│   │   │   # Handles PDF validation and text extraction.
│   │   │   # Extracts text page by page and preserves page numbers.
│   │   │
│   │   ├── youtube.py
│   │   │   # Handles YouTube URL validation and video identification.
│   │   │   # Retrieves video metadata and captions/transcripts.
│   │   │   # Preserves transcript timestamps.
│   │   │
│   │   └── ingestion.py
│   │       # Coordinates the resource processing pipeline.
│   │       # Extracts text, splits it into chunks,
│   │       # generates embeddings and creates vector indexes.
│   │
│   ├── ai/
│   │   # Contains AI, RAG and vector-search functionality.
│   │
│   │   ├── embeddings.py
│   │   │   # Loads the HuggingFace embedding model.
│   │   │   # Converts text chunks and questions into vectors.
│   │   │
│   │   ├── retrieval.py
│   │   │   # Uses FAISS to find relevant document chunks.
│   │   │   # Retrieves relevant context and source metadata.
│   │   │
│   │   └── generation.py
│   │       # Connects with Groq LLM.
│   │       # Builds prompts using retrieved context.
│   │       # Generates answers, summaries and quiz questions.
│   │       # Validates generated citations and structured output.
│   │
│   └── worker.py
│       # Handles background resource-processing jobs.
│       # Processes uploaded PDFs and YouTube transcripts.
│       # Manages processing status, retries and failed jobs.
│
├── tests/
│   # Contains automated tests for backend functionality.
│   # Tests APIs, authentication, PDF processing,
│   # resource ownership, RAG retrieval and AI responses.
│
├── uploads/
│   # Stores original uploaded PDF files during local development.
│   # Files are private and should not be publicly accessible.
│
├── faiss_index/
│   # Stores generated FAISS vector indexes and their metadata.
│   # Each resource has its own versioned index and manifest.
│
├── .env
│   # Stores actual environment variables and secret credentials.
│   # Example: MongoDB URL, Groq API key and session secret.
│   # Never upload this file to GitHub.
│
├── .env.example
│   # Shows the required environment variable names.
│   # Contains placeholder values, never real secrets.
│
├── requirements.txt
│   # Lists Python packages required to run the backend.
│   # Example: FastAPI, Uvicorn, PyMongo, Pydantic and FAISS.
│
└── .gitignore
    # Specifies files and folders Git should not track.
    # Excludes .env, virtual environment, uploads,
    # FAISS runtime files, cache and Python bytecode.