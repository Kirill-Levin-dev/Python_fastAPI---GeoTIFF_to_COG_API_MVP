from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.persistence.models import FileObject, ProcessingStatus, UploadStatus, User, new_uuid, utcnow
from app.schemas import FileStatusResponse, UploadInitiateRequest, UploadInitiateResponse
from app.services.files.service import file_status_response, owned_file
from app.services.queue.rq import RQQueueService
from app.services.raster.cog import validate_geotiff
from app.services.storage.minio import MinioStorage, ObjectInfo, ObjectNotFoundError, original_object_key

FINAL_UPLOAD_STATUSES = {UploadStatus.EXPIRED, UploadStatus.REJECTED}
ACTIVE_OR_DONE_PROCESSING_STATUSES = {
    ProcessingStatus.QUEUED,
    ProcessingStatus.PROCESSING,
    ProcessingStatus.SUCCEEDED,
}


class UploadedObjectMissingError(Exception):
    pass


class QueueingFailedError(Exception):
    pass


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def initiate_upload(
    payload: UploadInitiateRequest,
    user: User,
    db: Session,
    storage: MinioStorage,
    settings: Settings | None = None,
) -> UploadInitiateResponse:
    settings = settings or get_settings()
    file_id = new_uuid()
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=settings.signed_upload_ttl_seconds)
    file_obj = FileObject(
        id=file_id,
        owner_id=user.id,
        display_name=payload.display_name,
        original_bucket=settings.originals_bucket,
        original_object_key=original_object_key(user.id, file_id),
        signed_upload_expires_at=expires_at,
        upload_status=UploadStatus.PENDING,
        processing_status=ProcessingStatus.NOT_STARTED,
    )
    db.add(file_obj)
    db.commit()

    upload_url = storage.presigned_upload_url(
        file_obj.original_bucket,
        file_obj.original_object_key,
        settings.signed_upload_ttl_seconds,
    )
    return UploadInitiateResponse(file_id=file_id, upload_url=upload_url, expires_at=expires_at)


def complete_upload(
    file_id: str,
    user: User,
    db: Session,
    storage: MinioStorage,
    queue_service: RQQueueService,
) -> FileStatusResponse:
    file_obj = owned_file(db, file_id, user)

    if _completion_is_idempotent(file_obj):
        return file_status_response(file_obj)

    if _mark_expired_if_needed(file_obj, db):
        return file_status_response(file_obj)

    object_info = _load_object_info(storage, file_obj)
    if _reject_invalid_raster(storage, file_obj, db):
        return file_status_response(file_obj)

    _mark_uploaded(file_obj, object_info, db)
    _enqueue_processing(file_obj, queue_service, db)
    return file_status_response(file_obj)


def _completion_is_idempotent(file_obj: FileObject) -> bool:
    return (
        file_obj.upload_status in FINAL_UPLOAD_STATUSES
        or file_obj.processing_status in ACTIVE_OR_DONE_PROCESSING_STATUSES
    )


def _mark_expired_if_needed(file_obj: FileObject, db: Session) -> bool:
    if file_obj.upload_status != UploadStatus.PENDING:
        return False
    if datetime.now(timezone.utc) <= as_utc(file_obj.signed_upload_expires_at):
        return False

    file_obj.upload_status = UploadStatus.EXPIRED
    file_obj.processing_status = ProcessingStatus.NOT_STARTED
    file_obj.error_message = None
    db.commit()
    db.refresh(file_obj)
    return True


def _load_object_info(storage: MinioStorage, file_obj: FileObject) -> ObjectInfo:
    try:
        return storage.stat_object(file_obj.original_bucket, file_obj.original_object_key)
    except ObjectNotFoundError as exc:
        raise UploadedObjectMissingError(file_obj.id) from exc


def _reject_invalid_raster(storage: MinioStorage, file_obj: FileObject, db: Session) -> bool:
    is_valid, validation_error = validate_geotiff(storage, file_obj.original_bucket, file_obj.original_object_key)
    if is_valid:
        return False

    file_obj.upload_status = UploadStatus.REJECTED
    file_obj.processing_status = ProcessingStatus.FAILED
    file_obj.error_message = (validation_error or "Invalid raster")[:500]
    file_obj.completed_at = utcnow()
    db.commit()
    db.refresh(file_obj)
    return True


def _mark_uploaded(file_obj: FileObject, object_info: ObjectInfo, db: Session) -> None:
    file_obj.upload_status = UploadStatus.UPLOADED
    file_obj.processing_status = ProcessingStatus.NOT_STARTED
    file_obj.content_type = object_info.content_type
    file_obj.size_bytes = object_info.size_bytes
    file_obj.completed_at = utcnow()
    file_obj.error_message = None
    db.commit()


def _enqueue_processing(file_obj: FileObject, queue_service: RQQueueService, db: Session) -> None:
    try:
        queue_service.enqueue_cog_processing(file_obj.id)
    except Exception as exc:
        file_obj.processing_status = ProcessingStatus.FAILED
        file_obj.error_message = f"Failed to enqueue processing: {exc}"[:500]
        db.commit()
        raise QueueingFailedError(f"Failed to enqueue processing: {exc}") from exc

    file_obj.processing_status = ProcessingStatus.QUEUED
    file_obj.error_message = None
    db.commit()
    db.refresh(file_obj)
