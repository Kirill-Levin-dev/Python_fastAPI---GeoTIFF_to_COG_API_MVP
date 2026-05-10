from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.persistence.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid4())


class UploadStatus:
    PENDING = "pending"
    UPLOADED = "uploaded"
    EXPIRED = "expired"
    REJECTED = "rejected"


class ProcessingStatus:
    NOT_STARTED = "not_started"
    QUEUED = "queued"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    username: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    files: Mapped[list["FileObject"]] = relationship(back_populates="owner")


class FileObject(Base):
    __tablename__ = "files"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    original_bucket: Mapped[str] = mapped_column(String(255), nullable=False)
    original_object_key: Mapped[str] = mapped_column(String(1024), nullable=False)
    cog_bucket: Mapped[str | None] = mapped_column(String(255), nullable=True)
    cog_object_key: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    signed_upload_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    upload_status: Mapped[str] = mapped_column(String(32), default=UploadStatus.PENDING, nullable=False)
    processing_status: Mapped[str] = mapped_column(
        String(32), default=ProcessingStatus.NOT_STARTED, nullable=False
    )

    content_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    processing_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    processing_finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    owner: Mapped[User] = relationship(back_populates="files")


Index("ix_files_owner_id", FileObject.owner_id)
Index("ix_files_upload_status", FileObject.upload_status)
Index("ix_files_processing_status", FileObject.processing_status)
