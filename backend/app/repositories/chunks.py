from datetime import datetime, timezone
from bson import ObjectId

from app.models.chunk import DocumentChunkModel


async def save_document_chunks(
    db,
    document_id,
    user_id,
    chunks
):
    document_object_id = ObjectId(document_id)

    # Remove previous chunks if reprocessing
    await db.document_chunks.delete_many({
        "documentId": document_object_id,
        "userId": user_id
    })

    if not chunks:
        return 0

    now = datetime.now(timezone.utc)

    chunk_documents = []

    for chunk in chunks:

        # Validate chunk data using Pydantic model
        chunk_model = DocumentChunkModel(
            document_id=document_object_id,
            user_id=user_id,
            chunk_index=chunk["chunkIndex"],
            page_number=chunk["pageNumber"],
            text=chunk["text"],
            char_count=chunk["charCount"],
            created_at=now
        )

        # Convert model into MongoDB document
        chunk_documents.append(
            chunk_model.model_dump(by_alias=True)
        )

    # Insert chunks into MongoDB
    await db.document_chunks.insert_many(chunk_documents)

    # Update original document
    await db.documents.update_one(
        {
            "_id": document_object_id,
            "userId": user_id
        },
        {
            "$set": {
                "status": "chunked",
                "totalChunks": len(chunk_documents),
                "chunkedAt": now
            }
        }
    )

    return len(chunk_documents)