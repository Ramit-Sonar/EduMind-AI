from pathlib import Path
from uuid import uuid4

import logging

from app.services.chunk_service import create_document_chunks
from app.repositories.chunks import save_document_chunks
from app.services.vector_store import create_vector_index

from app.services.answer_service import generate_answer
from app.schemas.documents import RetrievalRequest

from app.services.retrieval_service import search_faiss_index

from app.services.embedding_service import generate_embeddings

from bson import ObjectId

import tempfile
from pathlib import Path

import cloudinary.utils

from starlette.concurrency import run_in_threadpool

from app.services.pdf_service import extract_pdf_text

from app.repositories.documents import save_extracted_text

from app.services.embedding_service import (
    generate_embeddings,
    MODEL_NAME
)

from app.repositories.embeddings import save_chunk_embeddings

import aiofiles
from app.cloudinary_config import cloudinary
import cloudinary.uploader

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Request,
    UploadFile,
    status
)

from starlette.concurrency import run_in_threadpool

from app.security import get_current_user

from app.repositories.documents import (
    create_document,
    get_user_documents,
    get_document_by_id,
    delete_document
)

from app.schemas.documents import (
    DocumentUploadResponse,
    DocumentListResponse,
    DocumentDetailResponse,
    DocumentDeleteResponse
)


router = APIRouter(
    prefix="/api/documents",
    tags=["Documents"]
)

logger = logging.getLogger(__name__)


# Temporary storage directory
BACKEND_DIR = Path(__file__).resolve().parents[2]

TEMP_DIR = BACKEND_DIR / "temp_uploads"

TEMP_DIR.mkdir(parents=True, exist_ok=True)


# Upload configuration
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB

CHUNK_SIZE = 1024 * 1024  # 1 MB


# Convert MongoDB document into safe API response
def public_document(document):

    return {
        "id": str(document["_id"]),
        "originalFilename": document["originalFilename"],
        "contentType": document["contentType"],
        "sizeBytes": document["sizeBytes"],
        "status": document["status"],
        "createdAt": document["createdAt"].isoformat()
    }


# ==========================================
# 1. UPLOAD PDF
# ==========================================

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

    temp_path = None
    cloudinary_public_id = None

    try:

        # ----------------------------------
        # STEP 1: Validate filename
        # ----------------------------------

        original_filename = Path(
            (file.filename or "").replace("\\", "/")
        ).name

        if not original_filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are allowed"
            )


        # ----------------------------------
        # STEP 2: Create temporary file
        # ----------------------------------

        temp_filename = f"{uuid4().hex}.pdf"

        temp_path = TEMP_DIR / temp_filename

        total_size = 0

        first_chunk = True


        # ----------------------------------
        # STEP 3: Read and validate PDF
        # ----------------------------------

        async with aiofiles.open(temp_path, "wb") as output:

            while True:

                chunk = await file.read(CHUNK_SIZE)

                if not chunk:
                    break

                total_size += len(chunk)

                # Check file size
                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="PDF must not exceed 20 MB"
                    )

                # Check PDF signature
                if first_chunk:

                    if not chunk.startswith(b"%PDF-"):
                        raise HTTPException(
                            status_code=400,
                            detail="Invalid PDF file"
                        )

                    first_chunk = False

                await output.write(chunk)


        # Reject empty file
        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty"
            )


        # ----------------------------------
        # STEP 4: Upload to Cloudinary
        # ----------------------------------

        cloudinary_result = await run_in_threadpool(
            cloudinary.uploader.upload,
            str(temp_path),
            resource_type="image",
            type="authenticated",
            asset_folder="edumind-ai/documents",
            public_id=uuid4().hex,
            overwrite=False,
            allowed_formats=["pdf"]
        )

        cloudinary_public_id = cloudinary_result["public_id"]

        cloudinary_url = cloudinary_result["secure_url"]


        # ----------------------------------
        # STEP 5: Save information in MongoDB
        # ----------------------------------

        db = request.app.state.db

        document = await create_document(
            db=db,
            user_id=current_user["_id"],
            original_filename=original_filename,
            cloudinary_url=cloudinary_url,
            cloudinary_public_id=cloudinary_public_id,
            file_size=total_size
        )


        # ----------------------------------
        # STEP 6: Return success response
        # ----------------------------------

        return {
            "message": "PDF uploaded successfully",
            "document": public_document(document)
        }


    except HTTPException:
        raise


    except Exception as error:

        # If Cloudinary succeeded but MongoDB failed,
        # remove the Cloudinary asset to avoid orphan files.

        if cloudinary_public_id:

            try:
                await run_in_threadpool(
                    cloudinary.uploader.destroy,
                    cloudinary_public_id,
                    resource_type="image",
                    type="authenticated",
                    invalidate=True
                )

            except Exception:
                # Log this error in production.
                pass

        raise HTTPException(
            status_code=500,
            detail="PDF upload failed. Please try again."
        )


    finally:

        # ----------------------------------
        # STEP 7: Delete temporary file
        # ----------------------------------

        if temp_path and temp_path.exists():

            temp_path.unlink(missing_ok=True)

        await file.close()


# ==========================================
# 2. GET ALL USER DOCUMENTS
# ==========================================

@router.get(
    "/",
    response_model=DocumentListResponse
)
async def list_documents(
    request: Request,
    current_user=Depends(get_current_user)
):

    db = request.app.state.db

    documents = await get_user_documents(
        db,
        current_user["_id"]
    )

    return {
        "documents": [
            public_document(document)
            for document in documents
        ]
    }


# ==========================================
# 3. GET SINGLE DOCUMENT
# ==========================================

@router.get(
    "/{document_id}",
    response_model=DocumentDetailResponse
)
async def get_document(
    document_id: str,
    request: Request,
    current_user=Depends(get_current_user)
):

    db = request.app.state.db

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

    return {
        "document": public_document(document)
    }


# ==========================================
# 4. DELETE DOCUMENT
# ==========================================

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

    # Find only the document owned by this user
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


    # Delete asset from Cloudinary
    result = await run_in_threadpool(
        cloudinary.uploader.destroy,
        document["cloudinaryPublicId"],
        resource_type=document["resourceType"],
        type=document["accessType"],
        invalidate=True
    )

    if result.get("result") not in ("ok", "not found"):

        raise HTTPException(
            status_code=502,
            detail="Could not delete document from cloud storage"
        )


    # Delete metadata from MongoDB
    deleted = await delete_document(
        db,
        document_id,
        current_user["_id"]
    )

    if not deleted:

        raise HTTPException(
            status_code=500,
            detail="Could not delete document record"
        )

    return {
        "message": "Document deleted successfully"
    }

@router.post("/{document_id}/process")
async def process_document(
    document_id: str,
    request: Request,
    current_user=Depends(get_current_user)
):

    db = request.app.state.db

    # Step 1: Find the document owned by this student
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

    # Step 2: Mark document as processing
    await db.documents.update_one(
        {"_id": document["_id"], "userId": current_user["_id"]},
        {"$set": {"status": "processing"}}
    )

    try:

        # Step 3: Generate authenticated Cloudinary URL
        download_url = cloudinary.utils.private_download_url(
            document["cloudinaryPublicId"],
            "pdf",
            resource_type="image",
            type="authenticated",
            expires_at=int(__import__("time").time()) + 300
        )

        # Step 4: Download PDF temporarily
        import httpx

        async with httpx.AsyncClient(timeout=60) as client:

            response = await client.get(download_url)

            response.raise_for_status()

            pdf_content = response.content

        # Step 5: Save downloaded PDF temporarily
        with tempfile.TemporaryDirectory() as temp_dir:

            temp_pdf_path = Path(temp_dir) / "document.pdf"

            temp_pdf_path.write_bytes(pdf_content)

            # Step 6: Extract text using PyMuPDF
            extracted_pages = await run_in_threadpool(
                extract_pdf_text,
                str(temp_pdf_path)
            )

        # Step 7: Save extracted text in MongoDB
        await save_extracted_text(
            db,
            document["_id"],
            current_user["_id"],
            extracted_pages
        )

        return {
            "message": "PDF processed successfully",
            "documentId": document_id,
            "totalPages": len(extracted_pages),
            "status": "ready"
        }

    except Exception as error:

        await db.documents.update_one(
            {
                "_id": document["_id"],
                "userId": current_user["_id"]
            },
            {
                "$set": {
                    "status": "failed",
                    "processingError": str(error)
                }
            }
        )

        raise HTTPException(
            status_code=500,
            detail="PDF processing failed. Please check the backend logs."
        )


@router.post("/{document_id}/chunk")
async def chunk_document(
    document_id: str,
    request: Request,
    current_user=Depends(get_current_user)
):

    db = request.app.state.db

    # 1. Find document and verify ownership
    document = await get_document_by_id(
        db,
        document_id,
        current_user["_id"]
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    # 2. Get previously extracted PDF text
    extracted_pages = document.get("extractedPages", [])

    if not extracted_pages:
        raise HTTPException(
            status_code=409,
            detail="Extract PDF text before creating chunks."
        )

    try:

        # 3. Divide extracted text into chunks
        chunks = create_document_chunks(extracted_pages)

        if not chunks:
            raise HTTPException(
                status_code=422,
                detail="No readable text available for chunking."
            )

        # 4. Save chunks in MongoDB
        total_chunks = await save_document_chunks(
            db,
            document_id,
            current_user["_id"],
            chunks
        )

        return {
            "message": "Document chunking completed successfully.",
            "documentId": document_id,
            "totalPages": len(extracted_pages),
            "totalChunks": total_chunks,
            "status": "chunked"
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Document chunking failed: %s",
            document_id
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to create document chunks."
        )

@router.post("/{document_id}/embed")
async def embed_document(
    document_id: str,
    request: Request,
    current_user=Depends(get_current_user)
):
    db = request.app.state.db

    # 1. Verify document ownership
    document = await get_document_by_id(
        db,
        document_id,
        current_user["_id"]
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    # 2. Check whether chunks exist
    query = {
        "documentId": document["_id"],
        "userId": current_user["_id"]
    }

    total_chunks = await db.document_chunks.count_documents(query)

    if total_chunks == 0:
        raise HTTPException(
            status_code=409,
            detail="Create document chunks before generating embeddings."
        )

    await db.documents.update_one(
        {"_id": document["_id"], "userId": current_user["_id"]},
        {"$set": {"status": "embedding"}}
    )

    try:
        cursor = db.document_chunks.find(query).sort("chunkIndex", 1)

        batch = []
        processed_chunks = 0

        async def process_batch(chunk_batch):

            texts = [
                chunk["text"]
                for chunk in chunk_batch
            ]

            # 3. Generate vectors without blocking the event loop
            vectors = await run_in_threadpool(
                generate_embeddings,
                texts
            )

            # 4. Prepare vectors for MongoDB
            chunk_embeddings = []

            for chunk, vector in zip(chunk_batch, vectors):

                chunk_embeddings.append({
                    "_id": chunk["_id"],
                    "embedding": vector,
                    "embeddingModel": MODEL_NAME
                })

            # 5. Save generated vectors
            await save_chunk_embeddings(
                db,
                chunk_embeddings
            )

        # Process chunks in batches of 32
        async for chunk in cursor:

            batch.append(chunk)

            if len(batch) == 32:

                await process_batch(batch)

                processed_chunks += len(batch)
                batch = []

        # Process remaining chunks
        if batch:

            await process_batch(batch)

            processed_chunks += len(batch)

        # 6. Update document status
        await db.documents.update_one(
            {"_id": document["_id"], "userId": current_user["_id"]},
            {
                "$set": {
                    "status": "embedded",
                    "totalEmbeddings": processed_chunks,
                    "embeddingModel": MODEL_NAME,
                    "embeddingDimension": 384
                }
            }
        )

        return {
            "message": "Document embeddings generated successfully.",
            "documentId": document_id,
            "totalChunks": processed_chunks,
            "embeddingModel": MODEL_NAME,
            "embeddingDimension": 384,
            "status": "embedded"
        }

    except Exception:

        logger.exception(
            "Embedding generation failed for document %s",
            document_id
        )

        # Allow the student to retry embedding generation
        await db.documents.update_one(
            {"_id": document["_id"], "userId": current_user["_id"]},
            {"$set": {"status": "chunked"}}
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to generate document embeddings."
        )

@router.post("/{document_id}/index")
async def index_document(
    document_id: str,
    request: Request,
    current_user=Depends(get_current_user)
):
    db = request.app.state.db

    # 1. Verify document ownership
    document = await get_document_by_id(
        db,
        document_id,
        current_user["_id"]
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    query = {
        "documentId": document["_id"],
        "userId": current_user["_id"]
    }

    try:

        # 2. Retrieve embedded chunks from MongoDB
        cursor = db.document_chunks.find(query).sort(
            "chunkIndex", 1
        )

        chunks = await cursor.to_list(length=None)

        if not chunks:
            raise HTTPException(
                status_code=409,
                detail="Generate embeddings before creating the FAISS index."
            )

        # 3. Check that all chunks have embeddings
        if any(not chunk.get("embedding") for chunk in chunks):
            raise HTTPException(
                status_code=409,
                detail="Some chunks are missing embeddings."
            )

        # 4. Build and save FAISS index
        result = await run_in_threadpool(
            create_vector_index,
            chunks,
            document_id
        )

        # 5. Update document status
        await db.documents.update_one(
            {
                "_id": document["_id"],
                "userId": current_user["_id"]
            },
            {
                "$set": {
                    "status": "indexed",
                    "totalVectors": result["totalVectors"],
                    "vectorDimension": result["dimension"]
                }
            }
        )

        return {
            "message": "FAISS vector index created successfully.",
            "documentId": document_id,
            "totalVectors": result["totalVectors"],
            "vectorDimension": result["dimension"],
            "status": "indexed"
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "FAISS indexing failed for document %s",
            document_id
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to create the FAISS vector index."
        )

@router.post("/{document_id}/search")
async def search_document(
    document_id: str,
    body: RetrievalRequest,
    request: Request,
    current_user=Depends(get_current_user)
):

    db = request.app.state.db

    # 1. Verify document ownership
    document = await get_document_by_id(
        db,
        document_id,
        current_user["_id"]
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    # 2. Check whether FAISS indexing is completed
    if document.get("status") != "indexed":
        raise HTTPException(
            status_code=409,
            detail="Create the FAISS index before searching."
        )

    try:

        # 3. Convert student's question into an embedding
        question_embeddings = await run_in_threadpool(
            generate_embeddings,
            [body.question]
        )

        query_embedding = question_embeddings[0]

        # 4. Search the selected document's FAISS index
        faiss_results = await run_in_threadpool(
            search_faiss_index,
            str(document["_id"]),
            query_embedding,
            body.top_k
        )

        if not faiss_results:
            return {
                "question": body.question,
                "totalResults": 0,
                "results": []
            }

        # 5. Convert MongoDB chunk IDs into ObjectIds
        chunk_ids = [
            ObjectId(item["chunkId"])
            for item in faiss_results
        ]

        # 6. Fetch matching chunks from MongoDB
        cursor = db.document_chunks.find({
            "_id": {"$in": chunk_ids},
            "documentId": document["_id"],
            "userId": current_user["_id"]
        })

        chunks = await cursor.to_list(length=len(chunk_ids))

        # 7. MongoDB $in does not guarantee result order.
        # Reorder chunks according to FAISS similarity ranking.
        chunks_by_id = {
            str(chunk["_id"]): chunk
            for chunk in chunks
        }

        results = []

        for item in faiss_results:

            chunk = chunks_by_id.get(item["chunkId"])

            if not chunk:
                continue

            results.append({
                "chunkId": str(chunk["_id"]),
                "chunkIndex": chunk["chunkIndex"],
                "pageNumber": chunk["pageNumber"],
                "text": chunk["text"],
                "similarityScore": round(item["score"], 4)
            })

        # 8. Return retrieved information
        return {
            "question": body.question,
            "totalResults": len(results),
            "results": results
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "Document retrieval failed for %s",
            document_id
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve relevant document content."
        )

@router.post("/{document_id}/ask")
async def ask_document(
    document_id: str,
    body: RetrievalRequest,
    request: Request,
    current_user=Depends(get_current_user)
):

    db = request.app.state.db

    # 1. Verify document ownership
    document = await get_document_by_id(
        db,
        document_id,
        current_user["_id"]
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    # 2. Check whether document is indexed
    if document.get("status") != "indexed":
        raise HTTPException(
            status_code=409,
            detail="Document must be indexed before asking questions."
        )

    try:

        # 3. Convert student's question into an embedding
        question_embeddings = await run_in_threadpool(
            generate_embeddings,
            [body.question]
        )

        query_embedding = question_embeddings[0]

        # 4. Retrieve relevant chunks from FAISS
        faiss_results = await run_in_threadpool(
            search_faiss_index,
            str(document["_id"]),
            query_embedding,
            body.top_k
        )

        if not faiss_results:
            return {
                "question": body.question,
                "answer": (
                    "I could not find relevant information "
                    "in your uploaded document."
                ),
                "sources": []
            }

        # 5. Fetch original chunk content from MongoDB
        chunk_ids = [
            ObjectId(item["chunkId"])
            for item in faiss_results
        ]

        cursor = db.document_chunks.find({
            "_id": {"$in": chunk_ids},
            "documentId": document["_id"],
            "userId": current_user["_id"]
        })

        chunks = await cursor.to_list(
            length=len(chunk_ids)
        )

        # 6. Preserve FAISS relevance order
        chunks_by_id = {
            str(chunk["_id"]): chunk
            for chunk in chunks
        }

        retrieved_chunks = []

        for item in faiss_results:

            chunk = chunks_by_id.get(item["chunkId"])

            if chunk:
                retrieved_chunks.append({
                    "chunkId": str(chunk["_id"]),
                    "chunkIndex": chunk["chunkIndex"],
                    "pageNumber": chunk["pageNumber"],
                    "text": chunk["text"],
                    "similarityScore": round(
                        item["score"], 4
                    )
                })

        if not retrieved_chunks:
            raise HTTPException(
                status_code=404,
                detail="No matching document chunks found."
            )

        # 7. Generate answer using Groq
        answer = await generate_answer(
            body.question,
            retrieved_chunks
        )

        # 8. Prepare source references
        sources = [
            {
                "chunkId": chunk["chunkId"],
                "pageNumber": chunk["pageNumber"],
                "similarityScore": chunk["similarityScore"]
            }
            for chunk in retrieved_chunks
        ]

        # 9. Return final response
        return {
            "question": body.question,
            "answer": answer,
            "sources": sources
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "AI question answering failed for document %s",
            document_id
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to generate an answer."
        )