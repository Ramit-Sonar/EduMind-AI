
from pydantic import BaseModel, EmailStr, Field, ConfigDict


# Data required when a student registers
class RegisterRequest(BaseModel):
    fullName: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


# Data required when a student logs in
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


# Public user information returned to the frontend
# Never include passwordHash in this schema.
class UserResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    fullName: str
    email: EmailStr
    createdAt: str
