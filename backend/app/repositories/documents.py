from datetime import datetime, timezone

from bson import ObjectId

from app.models.document import DocumentModel


async def create_document(
    db,
    user_id: ObjectId,
    original_filename: str,
    stored_filename: str,
    storage_path: str,
    file_size: int
):

    document = DocumentModel(
        userId=user_id,
        originalFilename=original_filename,
        storedFilename=stored_filename,
        storagePath=storage_path,
        contentType="application/pdf",
        sizeBytes=file_size,
        status="uploaded",
        createdAt=datetime.now(timezone.utc)
    )

    # Convert validated model into MongoDB dictionary.
    document_data = document.model_dump(by_alias=True)

    result = await db.documents.insert_one(document_data)

    document_data["_id"] = result.inserted_id

    return document_data


async def get_user_documents(
    db,
    user_id: ObjectId
):

    cursor = db.documents.find({
        "userId": user_id
    }).sort("createdAt", -1)

    documents = await cursor.to_list(length=100)

    return documents


async def get_document_by_id(
    db,
    document_id: str,
    user_id: ObjectId
):

    if not ObjectId.is_valid(document_id):
        return None

    return await db.documents.find_one({
        "_id": ObjectId(document_id),
        "userId": user_id
    })


async def delete_document(
    db,
    document_id: str,
    user_id: ObjectId
):

    if not ObjectId.is_valid(document_id):
        return False

    result = await db.documents.delete_one({
        "_id": ObjectId(document_id),
        "userId": user_id
    })

    return result.deleted_count == 1