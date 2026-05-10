from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=8)


class UserLogin(BaseModel):
    username: str
    password: str


class UserRead(BaseModel):
    id: str
    username: str

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UploadInitiateRequest(BaseModel):
    display_name: str | None = Field(default=None, max_length=255)


class UploadInitiateResponse(BaseModel):
    file_id: str
    upload_url: str
    expires_at: datetime
    headers: dict[str, str] = Field(default_factory=dict)


class FileStatusResponse(BaseModel):
    id: str
    display_name: str | None
    upload_status: str
    processing_status: str
    content_type: str | None
    size_bytes: int | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
    processing_started_at: datetime | None
    processing_finished_at: datetime | None
    cog_access_url: str | None = None


class FileListResponse(BaseModel):
    files: list[FileStatusResponse]
