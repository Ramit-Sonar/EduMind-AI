from datetime import datetime, timezone

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.models.user import UserModel


async def create_user(
    db,
    full_name: str,
    email: str,
    password_hash: str
):
    normalized_email = email.strip().lower()

    user = UserModel(
        fullName=full_name,
        email=normalized_email,
        emailNormalized=normalized_email,
        passwordHash=password_hash,
        createdAt=datetime.now(timezone.utc)
    )

    # Convert the validated model into a MongoDB document.
    user_document = user.model_dump(by_alias=True)

    try:
        result = await db.users.insert_one(user_document)

        user_document["_id"] = result.inserted_id

        return user_document

    except DuplicateKeyError:
        return None


async def get_user_by_email(db, email: str):

    normalized_email = email.strip().lower()

    return await db.users.find_one({
        "emailNormalized": normalized_email
    })


async def get_user_by_id(db, user_id: str):

    if not ObjectId.is_valid(user_id):
        return None

    return await db.users.find_one({
        "_id": ObjectId(user_id)
    })