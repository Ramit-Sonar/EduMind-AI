from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserModel(BaseModel):

    model_config = ConfigDict(
        populate_by_name=True
    )

    full_name: str = Field(
        alias="fullName",
        min_length=2,
        max_length=100
    )

    email: EmailStr

    email_normalized: EmailStr = Field(
        alias="emailNormalized"
    )

    password_hash: str = Field(
        alias="passwordHash"
    )

    created_at: datetime = Field(
        alias="createdAt"
    )