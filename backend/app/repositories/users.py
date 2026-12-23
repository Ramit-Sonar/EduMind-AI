
from datetime import datetime, timezone

from bson import ObjectId
from pymongo.errors import DuplicateKeyError


async def create_user(db, full_name: str, email: str, password_hash: str):
    """
    Create a new student in MongoDB.
    """

    user = {
        "fullName": full_name,
        "email": email,
        "emailNormalized": email.strip().lower(),
        "passwordHash": password_hash,
        "createdAt": datetime.now(timezone.utc)
    }

    try:
        result = await db.users.insert_one(user)
        user["_id"] = result.inserted_id

        return user

    except DuplicateKeyError:
        return None


async def get_user_by_email(db, email: str):
    """
    Find a student using their normalized email.
    """

    return await db.users.find_one({
        "emailNormalized": email.strip().lower()
    })


async def get_user_by_id(db, user_id: str):
    """
    Find a student using their MongoDB ID.
    """

    if not ObjectId.is_valid(user_id):
        return None

    return await db.users.find_one({
        "_id": ObjectId(user_id)
    })
