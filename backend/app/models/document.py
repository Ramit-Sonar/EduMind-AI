from datetime import datetime
from typing import Literal

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field


class DocumentModel(BaseModel):

    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True
    )

    user_id: ObjectId = Field(alias="userId")

    original_filename: str = Field(alias="originalFilename")

    cloudinary_url: str = Field(alias="cloudinaryUrl")

    cloudinary_public_id: str = Field(alias="cloudinaryPublicId")

    resource_type: str = Field(alias="resourceType")

    access_type: str = Field(alias="accessType")

    content_type: str = Field(alias="contentType")

    size_bytes: int = Field(alias="sizeBytes", gt=0)

    status: Literal[
        "uploaded",
        "processing",
        "ready",
        "chunked",
        "embedding",
        "embedded",
        "indexed",
        "failed"
    ] = "uploaded"

    created_at: datetime = Field(alias="createdAt")