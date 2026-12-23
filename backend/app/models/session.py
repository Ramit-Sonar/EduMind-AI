from datetime import datetime

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field


class SessionModel(BaseModel):

    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True
    )

    user_id: ObjectId = Field(
        alias="userId"
    )

    token_digest: str = Field(
        alias="tokenDigest"
    )

    created_at: datetime = Field(
        alias="createdAt"
    )

    expires_at: datetime = Field(
        alias="expiresAt"
    )