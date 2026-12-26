from datetime import datetime, timezone

from bson import ObjectId

from app.models.document import DocumentModel


async def create_document(
    db,
    user_id: ObjectId,
    original_filename: str,
    cloudinary_url: str,
    cloudinary_public_id: str,
    file_size: int
):
    document = DocumentModel(
        userId=user_id,
        originalFilename=original_filename,
        cloudinaryUrl=cloudinary_url,
        cloudinaryPublicId=cloudinary_public_id,
        resourceType="image",
        accessType="authenticated",
        contentType="application/pdf",
        sizeBytes=file_size,
        status="uploaded",
        createdAt=datetime.now(timezone.utc)
    )

    document_data = document.model_dump(by_alias=True)

    result = await db.documents.insert_one(document_data)

    document_data["_id"] = result.inserted_id

    return document_data


async def get_user_documents(db, user_id: ObjectId):
    cursor = (
        db.documents
        .find({"userId": user_id})
        .sort("createdAt", -1)
    )

    return await cursor.to_list(length=100)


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

async def save_extracted_text(db, document_id, user_id, extracted_pages):

    from bson import ObjectId
    from datetime import datetime, timezone

    result = await db.documents.update_one(
        {
            "_id": ObjectId(document_id),
            "userId": user_id
        },
        {
            "$set": {
                "extractedPages": extracted_pages,
                "status": "ready",
                "processedAt": datetime.now(timezone.utc)
            }
        }
    )

    return result.modified_count == 1