from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(min_length=8, max_length=128, pattern=r"\S")


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class Record(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def restore_utc(cls, value: datetime) -> datetime:
        # SQLite хранит время UTC без смещения.
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


class UserResponse(Record):
    username: str


class SessionResponse(Record):
    user_id: int


class MessageCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    content: str = Field(min_length=1, max_length=2000)


class MessageResponse(Record):
    session_id: int
    role: Literal["user", "assistant"]
    content: str


class ChatResponse(BaseModel):
    user_message: MessageResponse
    bot_message: MessageResponse
