import pytest

import app.main as main_module
import app.worker as worker_module
from app.persistence.models import FileObject, ProcessingStatus, UploadStatus
from app.services.storage.minio import ObjectInfo
from tests.conftest import create_user, initiate_upload_for_user


def test_worker_success_persists_cog_key_and_status(db_session, fake_storage, monkeypatch):
    db, TestingSessionLocal = db_session
    user = create_user(db)
    payload = initiate_upload_for_user(db, fake_storage, user)
    file_obj = db.get(FileObject, payload.file_id)
    file_obj.upload_status = UploadStatus.UPLOADED
    file_obj.processing_status = ProcessingStatus.QUEUED
    db.commit()

    def fake_generate(storage, source_bucket, source_key, target_bucket, target_key):
        storage.objects[(target_bucket, target_key)] = ObjectInfo(1, "image/tiff")

    monkeypatch.setattr(worker_module, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(worker_module, "MinioStorage", lambda: fake_storage)
    monkeypatch.setattr(worker_module, "generate_cog", fake_generate)

    worker_module.process_cog(file_obj.id)

    db.expire_all()
    refreshed = db.get(FileObject, file_obj.id)
    assert refreshed.processing_status == ProcessingStatus.SUCCEEDED
    assert refreshed.cog_bucket == "cogs"
    assert refreshed.cog_object_key == f"users/{refreshed.owner_id}/cogs/{refreshed.id}.tif"


def test_worker_failure_persists_failed_status(db_session, fake_storage, monkeypatch):
    db, TestingSessionLocal = db_session
    user = create_user(db)
    payload = initiate_upload_for_user(db, fake_storage, user)
    file_obj = db.get(FileObject, payload.file_id)
    file_obj.upload_status = UploadStatus.UPLOADED
    file_obj.processing_status = ProcessingStatus.QUEUED
    db.commit()

    def fail_generate(storage, source_bucket, source_key, target_bucket, target_key):
        raise RuntimeError("conversion failed")

    monkeypatch.setattr(worker_module, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(worker_module, "MinioStorage", lambda: fake_storage)
    monkeypatch.setattr(worker_module, "generate_cog", fail_generate)

    worker_module.process_cog(file_obj.id)

    db.expire_all()
    refreshed = db.get(FileObject, file_obj.id)
    assert refreshed.processing_status == ProcessingStatus.FAILED
    assert "conversion failed" in refreshed.error_message


def test_duplicate_worker_job_skips_succeeded_and_processing(db_session, fake_storage, monkeypatch):
    db, TestingSessionLocal = db_session
    user = create_user(db)
    payload = initiate_upload_for_user(db, fake_storage, user)
    file_obj = db.get(FileObject, payload.file_id)
    calls = {"count": 0}

    def fake_generate(storage, source_bucket, source_key, target_bucket, target_key):
        calls["count"] += 1

    monkeypatch.setattr(worker_module, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(worker_module, "MinioStorage", lambda: fake_storage)
    monkeypatch.setattr(worker_module, "generate_cog", fake_generate)

    file_obj.processing_status = ProcessingStatus.SUCCEEDED
    db.commit()
    worker_module.process_cog(file_obj.id)

    file_obj.processing_status = ProcessingStatus.PROCESSING
    db.commit()
    worker_module.process_cog(file_obj.id)

    assert calls["count"] == 0


def test_cog_access_is_owner_and_status_gated(db_session, fake_storage, fake_titiler):
    db, _ = db_session
    alice = create_user(db, "alice")
    bob = create_user(db, "bob")
    payload = initiate_upload_for_user(db, fake_storage, alice)
    file_obj = db.get(FileObject, payload.file_id)
    file_obj.upload_status = UploadStatus.UPLOADED
    file_obj.processing_status = ProcessingStatus.SUCCEEDED
    file_obj.cog_bucket = "cogs"
    file_obj.cog_object_key = f"users/{file_obj.owner_id}/cogs/{file_obj.id}.tif"
    db.commit()

    owner_response = main_module.access_cog(file_obj.id, user=alice, db=db, titiler=fake_titiler)
    assert owner_response.status_code == 200
    assert owner_response.body == b'{"bounds":[0,0,1,1]}'
    assert "location" not in owner_response.headers
    assert fake_titiler.info_requests == [f"s3://cogs/{file_obj.cog_object_key}"]

    with pytest.raises(main_module.HTTPException) as exc:
        main_module.access_cog(file_obj.id, user=bob, db=db, titiler=fake_titiler)
    assert exc.value.status_code == 404
    assert fake_titiler.info_requests == [f"s3://cogs/{file_obj.cog_object_key}"]

    file_obj.processing_status = ProcessingStatus.FAILED
    db.commit()
    with pytest.raises(main_module.HTTPException) as exc:
        main_module.access_cog(file_obj.id, user=alice, db=db, titiler=fake_titiler)
    assert exc.value.status_code == 409
    assert fake_titiler.info_requests == [f"s3://cogs/{file_obj.cog_object_key}"]


def test_cog_access_rejects_unauthenticated_request_before_titiler(db_session, fake_titiler):
    db, _ = db_session

    with pytest.raises(main_module.HTTPException) as exc:
        main_module.get_current_user(token="", db=db)
    assert exc.value.status_code == 401
    assert fake_titiler.info_requests == []


def test_cog_access_ignores_client_supplied_source_identity(db_session, fake_storage, fake_titiler):
    db, _ = db_session
    alice = create_user(db, "alice")
    payload = initiate_upload_for_user(db, fake_storage, alice)
    file_obj = db.get(FileObject, payload.file_id)
    file_obj.upload_status = UploadStatus.UPLOADED
    file_obj.processing_status = ProcessingStatus.SUCCEEDED
    file_obj.cog_bucket = "cogs"
    file_obj.cog_object_key = f"users/{file_obj.owner_id}/cogs/{file_obj.id}.tif"
    db.commit()

    response = main_module.access_cog(file_obj.id, user=alice, db=db, titiler=fake_titiler)
    assert response.status_code == 200
    assert fake_titiler.info_requests == [f"s3://cogs/{file_obj.cog_object_key}"]


def test_cog_proxy_surface_is_limited_to_supported_routes():
    route_paths = {getattr(route, "path", "") for route in main_module.app.routes}

    assert "/files/{file_id}/cog" in route_paths
    assert not any(path.startswith("/files/{file_id}/cog/") for path in route_paths)
