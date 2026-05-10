from sqlalchemy import select
from sqlalchemy.orm import Session

from app.persistence.models import FileObject, ProcessingStatus, User
from app.schemas import FileListResponse, FileStatusResponse


class FileObjectNotFoundError(Exception):
    pass


def owned_file(db: Session, file_id: str, user: User) -> FileObject:
    file_obj = db.scalar(select(FileObject).where(FileObject.id == file_id, FileObject.owner_id == user.id))
    if file_obj is None:
        raise FileObjectNotFoundError(file_id)
    return file_obj


def file_status_response(file_obj: FileObject, include_access_url: bool = True) -> FileStatusResponse:
    cog_access_url = None
    if include_access_url and file_obj.processing_status == ProcessingStatus.SUCCEEDED:
        cog_access_url = f"/files/{file_obj.id}/cog"

    return FileStatusResponse(
        id=file_obj.id,
        display_name=file_obj.display_name,
        upload_status=file_obj.upload_status,
        processing_status=file_obj.processing_status,
        content_type=file_obj.content_type,
        size_bytes=file_obj.size_bytes,
        error_message=file_obj.error_message,
        created_at=file_obj.created_at,
        updated_at=file_obj.updated_at,
        completed_at=file_obj.completed_at,
        processing_started_at=file_obj.processing_started_at,
        processing_finished_at=file_obj.processing_finished_at,
        cog_access_url=cog_access_url,
    )


def file_status(db: Session, file_id: str, user: User) -> FileStatusResponse:
    return file_status_response(owned_file(db, file_id, user))


def list_file_statuses(db: Session, user: User) -> FileListResponse:
    files = db.scalars(select(FileObject).where(FileObject.owner_id == user.id).order_by(FileObject.created_at))
    return FileListResponse(files=[file_status_response(file_obj) for file_obj in files])
