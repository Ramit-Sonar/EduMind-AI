from pathlib import Path
from uuid import uuid4

import aiofiles

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Request,
    UploadFile,
    status
)

from app.schemas.documents import (
    DocumentUploadResponse,
    DocumentListResponse,
    DocumentDetailResponse,
    DocumentDeleteResponse
)

from app.security import get_current_user

from app.repositories.documents import (
    create_document,
    get_user_documents,
    get_document_by_id,
    delete_document
)


router = APIRouter(
    prefix="/api/documents",
    tags=["Documents"]
)


# -----------------------------------------
# STORAGE CONFIGURATION
# -----------------------------------------

BACKEND_DIR = Path(__file__).resolve().parents[2]

UPLOAD_DIR = BACKEND_DIR / "uploads" / "documents"

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB

CHUNK_SIZE = 1024 * 1024  # 1 MB


# Create upload directory if it doesn't exist.

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# -----------------------------------------
# PUBLIC DOCUMENT RESPONSE
# -----------------------------------------

def public_document(document):

    return {
        "id": str(document["_id"]),
        "originalFilename": document["originalFilename"],
        "contentType": document["contentType"],
        "sizeBytes": document["sizeBytes"],
        "status": document["status"],
        "createdAt": document["createdAt"].isoformat()
    }


# -----------------------------------------
# UPLOAD PDF
# -----------------------------------------

@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED
)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    current_user=Depends(get_current_user)
):

    # Get MongoDB database.
    db = request.app.state.db

    # Extract a safe original filename.
    original_filename = Path(
        (file.filename or "").replace("\\", "/")
    ).name

    # Check PDF extension.
    if Path(original_filename).suffix.lower() != ".pdf":

        await file.close()

        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    # Generate a unique server-side filename.
    stored_filename = f"{uuid4().hex}.pdf"

    file_path = UPLOAD_DIR / stored_filename

    total_size = 0

    try:

        # Read first chunk.
        first_chunk = await file.read(CHUNK_SIZE)

        # Reject empty files.
        if not first_chunk:

            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty"
            )

        # Check PDF signature.
        if not first_chunk.startswith(b"%PDF-"):

            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file"
            )

        # Save PDF in chunks.
        async with aiofiles.open(
            file_path,
            "wb"
        ) as output_file:

            chunk = first_chunk

            while chunk:

                total_size += len(chunk)

                # Enforce 20 MB limit.
                if total_size > MAX_FILE_SIZE:

                    raise HTTPException(
                        status_code=413,
                        detail="PDF size must not exceed 20 MB"
                    )

                await output_file.write(chunk)

                chunk = await file.read(CHUNK_SIZE)

        # Save PDF metadata in MongoDB.
        document = await create_document(
            db=db,
            user_id=current_user["_id"],
            original_filename=original_filename,
            stored_filename=stored_filename,
            storage_path=f"uploads/documents/{stored_filename}",
            file_size=total_size
        )

        return {
            "message": "PDF uploaded successfully",
            "document": public_document(document)
        }

    except HTTPException:

        # Remove partially uploaded file.
        file_path.unlink(missing_ok=True)

        raise

    except Exception:

        # Remove file if database insertion or upload fails.
        file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Failed to upload PDF"
        )

    finally:

        await file.close()


# -----------------------------------------
# LIST USER DOCUMENTS
# -----------------------------------------

@router.get(
    "/",
    response_model=DocumentListResponse
)
async def list_documents(
    request: Request,
    current_user=Depends(get_current_user)
):

    documents = await get_user_documents(
        request.app.state.db,
        current_user["_id"]
    )

    return {
        "documents": [
            public_document(document)
            for document in documents
        ]
    }


# -----------------------------------------
# GET SINGLE DOCUMENT
# -----------------------------------------

@router.get(
    "/{document_id}",
    response_model=DocumentDetailResponse
)
async def get_document(
    document_id: str,
    request: Request,
    current_user=Depends(get_current_user)
):

    document = await get_document_by_id(
        request.app.state.db,
        document_id,
        current_user["_id"]
    )

    if not document:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    return {
        "document": public_document(document)
    }


# -----------------------------------------
# DELETE DOCUMENT
# -----------------------------------------

@router.delete(
    "/{document_id}",
    response_model=DocumentDeleteResponse
)
async def remove_document(
    document_id: str,
    request: Request,
    current_user=Depends(get_current_user)
):

    db = request.app.state.db

    # Find document belonging to current user.
    document = await get_document_by_id(
        db,
        document_id,
        current_user["_id"]
    )

    if not document:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    file_path = UPLOAD_DIR / document["storedFilename"]

    # Delete physical PDF.
    file_path.unlink(missing_ok=True)

    # Delete MongoDB metadata.
    await delete_document(
        db,
        document_id,
        current_user["_id"]
    )

    return {
        "message": "Document deleted successfully"
    }