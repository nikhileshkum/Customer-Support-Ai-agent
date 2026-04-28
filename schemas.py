from pydantic import BaseModel, Field, validator
from typing import Optional


class ChatRequest(BaseModel):
    """Validate incoming chat requests"""

    message: str = Field(..., min_length=1, max_length=1000)
    user_id: Optional[str] = Field(default="default", min_length=1, max_length=100)

    @validator("message")
    def message_not_empty(cls, v):
        """Ensure message is not just whitespace"""
        if not v.strip():
            raise ValueError("Message cannot be empty or whitespace only")
        return v.strip()

    @validator("user_id")
    def user_id_valid(cls, v):
        """Ensure user_id is valid"""
        if not v.strip():
            raise ValueError("User ID cannot be empty or whitespace only")
        return v.strip()

    class Config:
        """Pydantic configuration"""

        schema_extra = {
            "example": {
                "message": "Track my order",
                "user_id": "user123",
            }
        }


class ChatResponse(BaseModel):
    """Chat response model"""

    response: str = Field(..., min_length=1)
    user_id: Optional[str] = None
    intent: Optional[str] = None

    class Config:
        """Pydantic configuration"""

        schema_extra = {
            "example": {
                "response": "📦 Please enter your Order ID to track order.",
                "user_id": "user123",
                "intent": "order_status",
            }
        }

class LoginRequest(BaseModel):
    """Validate subscriber email requests"""

    email: str = Field(..., min_length=5, max_length=255)

    @validator("email")
    def email_must_be_valid(cls, v):
        if "@" not in v or "." not in v:
            raise ValueError("Must be a valid email address")
        return v.strip()

    class Config:
        schema_extra = {
            "example": {
                "email": "user@example.com"
            }
        }