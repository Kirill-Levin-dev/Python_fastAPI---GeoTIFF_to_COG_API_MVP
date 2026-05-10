from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import inspect

import app.main as main_module
import app.services.uploads.service as upload_service
from app.persistence.models import FileObject, ProcessingStatus, UploadStatus
from app.services.storage.minio import ObjectInfo
from tests.conftest import create_user, expire_file, initiate_upload_for_user, login_token


def test_signed_upload_initiation_uses_server_keys_and_does_not_persist_urls(db_session, fake_storage):
    db, _ = db_session
    user = create_user(db)
    token = login_token(db)
    assert token

    payload = initiate_upload_for_user(db, fake_storage, user)
    assert payload.upload_url.startswith("https://minio.test/originals/users/")
    assert payload.file_id in payload.upload_url

    file_obj = db.get(FileObject, payload.file_id)
    assert file_obj is not None
    assert file_obj.upload_status == UploadStatus.PENDING
    assert file_obj.processing_status == ProcessingStatus.NOT_STARTED
    assert file_obj.original_bucket == "originals"
    assert file_obj.original_object_key.startswith(f"users/{file_obj.owner_id}/uploads/{file_obj.id}/")

    columns = {column["name"] for column in inspect(db.bind).get_columns("files")}
    assert "original_url" not in columns
    assert "cog_url" not in columns


def test_completion_success_enqueues_processing(db_session, fake_storage, fake_queue, monkeypatch):
    db, _ = db_session
    user = create_user(db)
    payload = initiate_upload_for_user(db, fake_storage, user)
    file_obj = db.get(FileObject, payload.file_id)
    fake_storage.objects[(file_obj.original_bucket, file_obj.original_object_key)] = ObjectInfo(123, "image/tiff")
    monkeypatch.setattr(upload_service, "validate_geotiff", lambda storage, bucket, key: (True, None))

    body = main_module.complete_upload(
        file_id=file_obj.id,
        user=user,
        db=db,
        storage=fake_storage,
        queue_service=fake_queue,
    )
    assert body.upload_status == UploadStatus.UPLOADED
    assert body.processing_status == ProcessingStatus.QUEUED
    assert fake_queue.enqueued == [file_obj.id]

    db.refresh(file_obj)
    assert file_obj.content_type == "image/tiff"
    assert file_obj.size_bytes == 123


def test_completion_missing_object_does_not_enqueue(db_session, fake_storage, fake_queue):
    db, _ = db_session
    user = create_user(db)
    payload = initiate_upload_for_user(db, fake_storage, user)
    file_obj = db.get(FileObject, payload.file_id)

    try:
        main_module.complete_upload(
            file_id=file_obj.id,
            user=user,
            db=db,
            storage=fake_storage,
            queue_service=fake_queue,
        )
    except main_module.HTTPException as exc:
        assert exc.status_code == 400
    else:
        raise AssertionError("expected HTTPException")
    assert fake_queue.enqueued == []


def test_completion_marks_expired_pending_upload(db_session, fake_storage, fake_queue):
    db, _ = db_session
    user = create_user(db)
    payload = initiate_upload_for_user(db, fake_storage, user)
    file_obj = db.get(FileObject, payload.file_id)
    expire_file(db, file_obj)

    response = main_module.complete_upload(
        file_id=file_obj.id,
        user=user,
        db=db,
        storage=fake_storage,
        queue_service=fake_queue,
    )
    assert response.upload_status == UploadStatus.EXPIRED
    assert response.processing_status == ProcessingStatus.NOT_STARTED
    assert fake_queue.enqueued == []


def test_completion_retry_after_queued_does_not_expire(db_session, fake_storage, fake_queue):
    db, _ = db_session
    user = create_user(db)
    payload = initiate_upload_for_user(db, fake_storage, user)
    file_obj = db.get(FileObject, payload.file_id)
    file_obj.upload_status = UploadStatus.UPLOADED
    file_obj.processing_status = ProcessingStatus.QUEUED
    file_obj.signed_upload_expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()

    response = main_module.complete_upload(
        file_id=file_obj.id,
        user=user,
        db=db,
        storage=fake_storage,
        queue_service=fake_queue,
    )
    assert response.upload_status == UploadStatus.UPLOADED
    assert response.processing_status == ProcessingStatus.QUEUED


def test_invalid_raster_rejected(db_session, fake_storage, fake_queue, monkeypatch):
    db, _ = db_session
    user = create_user(db)
    payload = initiate_upload_for_user(db, fake_storage, user)
    file_obj = db.get(FileObject, payload.file_id)
    fake_storage.objects[(file_obj.original_bucket, file_obj.original_object_key)] = ObjectInfo(123, "text/plain")
    monkeypatch.setattr(upload_service, "validate_geotiff", lambda storage, bucket, key: (False, "not a raster"))

    response = main_module.complete_upload(
        file_id=file_obj.id,
        user=user,
        db=db,
        storage=fake_storage,
        queue_service=fake_queue,
    )
    assert response.upload_status == UploadStatus.REJECTED
    assert response.processing_status == ProcessingStatus.FAILED
    assert response.error_message == "not a raster"
    assert fake_queue.enqueued == []


def test_owner_scoped_status_and_listing(db_session, fake_storage):
    db, _ = db_session
    alice = create_user(db, "alice")
    bob = create_user(db, "bob")
    alice_upload = initiate_upload_for_user(db, fake_storage, alice, "alice.tif")
    bob_upload = initiate_upload_for_user(db, fake_storage, bob, "bob.tif")

    alice_status = main_module.get_file_status(alice_upload.file_id, user=alice, db=db)
    assert alice_status.id == alice_upload.file_id

    with pytest.raises(main_module.HTTPException) as exc:
        main_module.get_file_status(alice_upload.file_id, user=bob, db=db)
    assert exc.value.status_code == 404

    alice_list = main_module.list_files(user=alice, db=db)
    listed_ids = {file_obj.id for file_obj in alice_list.files}
    assert alice_upload.file_id in listed_ids
    assert bob_upload.file_id not in listed_ids
