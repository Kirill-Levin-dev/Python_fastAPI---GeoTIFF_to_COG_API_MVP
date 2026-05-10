from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile

from minio import Minio
from minio.error import S3Error

from app.core.config import Settings, get_settings


@dataclass(frozen=True)
class ObjectInfo:
    size_bytes: int | None
    content_type: str | None


class ObjectNotFoundError(Exception):
    pass


MISSING_OBJECT_CODES = {"NoSuchKey", "NoSuchBucket", "NoSuchObject"}


def original_object_key(owner_id: str, file_id: str) -> str:
    return f"users/{owner_id}/uploads/{file_id}/original.tif"


def cog_object_key(owner_id: str, file_id: str) -> str:
    return f"users/{owner_id}/cogs/{file_id}.tif"


class MinioStorage:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.client = Minio(
            self.settings.minio_endpoint,
            access_key=self.settings.minio_access_key,
            secret_key=self.settings.minio_secret_key,
            secure=self.settings.minio_secure,
            region=self.settings.minio_region,
        )

    def _presigned_client(self) -> Minio:
        return Minio(
            self.settings.minio_presigned_endpoint,
            access_key=self.settings.minio_access_key,
            secret_key=self.settings.minio_secret_key,
            secure=self.settings.minio_secure,
            region=self.settings.minio_region,
        )

    def ensure_buckets(self) -> None:
        for bucket in (self.settings.originals_bucket, self.settings.cogs_bucket):
            if not self.client.bucket_exists(bucket):
                self.client.make_bucket(bucket)

    def presigned_upload_url(self, bucket: str, object_key: str, expires_seconds: int) -> str:
        return self._presigned_client().presigned_put_object(
            bucket,
            object_key,
            expires=timedelta(seconds=expires_seconds),
        )

    def stat_object(self, bucket: str, object_key: str) -> ObjectInfo:
        try:
            stat = self.client.stat_object(bucket, object_key)
        except S3Error as exc:
            if _is_missing_object(exc):
                raise ObjectNotFoundError(object_key) from exc
            raise
        return ObjectInfo(size_bytes=stat.size, content_type=stat.content_type)

    def download_to_temp(self, bucket: str, object_key: str, suffix: str = ".tif") -> Path:
        tmp = NamedTemporaryFile(delete=False, suffix=suffix)
        tmp.close()
        try:
            self.client.fget_object(bucket, object_key, tmp.name)
        except S3Error as exc:
            Path(tmp.name).unlink(missing_ok=True)
            if _is_missing_object(exc):
                raise ObjectNotFoundError(object_key) from exc
            raise
        return Path(tmp.name)

    def upload_file(self, bucket: str, object_key: str, path: Path, content_type: str = "image/tiff") -> None:
        self.ensure_buckets()
        self.client.fput_object(bucket, object_key, str(path), content_type=content_type)


def _is_missing_object(exc: S3Error) -> bool:
    return getattr(exc, "code", "") in MISSING_OBJECT_CODES


def get_storage() -> MinioStorage:
    storage = MinioStorage()
    storage.ensure_buckets()
    return storage
