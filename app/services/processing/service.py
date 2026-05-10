from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.persistence.models import FileObject, ProcessingStatus, utcnow
from app.services.storage.minio import MinioStorage, cog_object_key

CogGenerator = Callable[[MinioStorage, str, str, str, str], None]


def process_cog_file(
    file_id: str,
    db: Session,
    storage: MinioStorage,
    settings: Settings,
    generate_cog: CogGenerator,
) -> None:
    file_obj = db.scalar(select(FileObject).where(FileObject.id == file_id))
    if file_obj is None or _should_skip(file_obj):
        return

    _mark_processing(file_obj, db)
    target_bucket, target_key = _target_cog_location(file_obj, settings)

    try:
        storage.ensure_buckets()
        generate_cog(storage, file_obj.original_bucket, file_obj.original_object_key, target_bucket, target_key)
    except Exception as exc:
        _mark_failed(file_obj, exc)
    else:
        _mark_succeeded(file_obj, target_bucket, target_key)

    db.commit()


def _should_skip(file_obj: FileObject) -> bool:
    return file_obj.processing_status in {ProcessingStatus.SUCCEEDED, ProcessingStatus.PROCESSING}


def _mark_processing(file_obj: FileObject, db: Session) -> None:
    file_obj.processing_status = ProcessingStatus.PROCESSING
    file_obj.processing_started_at = utcnow()
    file_obj.error_message = None
    db.commit()


def _target_cog_location(file_obj: FileObject, settings: Settings) -> tuple[str, str]:
    return settings.cogs_bucket, file_obj.cog_object_key or cog_object_key(file_obj.owner_id, file_obj.id)


def _mark_succeeded(file_obj: FileObject, bucket: str, object_key: str) -> None:
    file_obj.cog_bucket = bucket
    file_obj.cog_object_key = object_key
    file_obj.processing_status = ProcessingStatus.SUCCEEDED
    file_obj.processing_finished_at = utcnow()
    file_obj.error_message = None


def _mark_failed(file_obj: FileObject, exc: Exception) -> None:
    file_obj.processing_status = ProcessingStatus.FAILED
    file_obj.processing_finished_at = utcnow()
    file_obj.error_message = str(exc)[:500]
