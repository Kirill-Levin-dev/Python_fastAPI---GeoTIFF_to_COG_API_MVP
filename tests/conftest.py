from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.main as main_module
from app.persistence.database import Base
from app.persistence.models import User
from app.schemas import UploadInitiateRequest, UserCreate, UserLogin
from app.services.storage.minio import ObjectInfo, ObjectNotFoundError
from app.services.titiler.client import TiTilerResponse


class FakeStorage:
    def __init__(self) -> None:
        self.objects: dict[tuple[str, str], ObjectInfo] = {}
        self.uploaded: list[tuple[str, str]] = []

    def ensure_buckets(self) -> None:
        return None

    def presigned_upload_url(self, bucket: str, object_key: str, expires_seconds: int) -> str:
        return f"https://minio.test/{bucket}/{object_key}?ttl={expires_seconds}"

    def stat_object(self, bucket: str, object_key: str) -> ObjectInfo:
        try:
            return self.objects[(bucket, object_key)]
        except KeyError as exc:
            raise ObjectNotFoundError(object_key) from exc

    def download_to_temp(self, bucket: str, object_key: str, suffix: str = ".tif"):
        raise NotImplementedError

    def upload_file(self, bucket: str, object_key: str, path, content_type: str = "image/tiff") -> None:
        self.uploaded.append((bucket, object_key))
        self.objects[(bucket, object_key)] = ObjectInfo(size_bytes=1, content_type=content_type)


class FakeTiTiler:
    def __init__(self) -> None:
        self.info_requests: list[str] = []

    def cog_info(self, cog_href: str):
        self.info_requests.append(cog_href)
        return TiTilerResponse(
            content=b'{"bounds":[0,0,1,1]}',
            status_code=200,
            media_type="application/json",
            headers={"x-titiler": "proxied"},
        )


class FakeQueue:
    def __init__(self) -> None:
        self.enqueued: list[str] = []
        self.fail = False

    def enqueue_cog_processing(self, file_id: str) -> str:
        if self.fail:
            raise RuntimeError("queue unavailable")
        self.enqueued.append(file_id)
        return f"job-{file_id}"


@pytest.fixture()
def db_session(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(engine)
    db = TestingSessionLocal()
    try:
        yield db, TestingSessionLocal
    finally:
        db.close()
        Base.metadata.drop_all(engine)


@pytest.fixture()
def fake_storage() -> FakeStorage:
    return FakeStorage()


@pytest.fixture()
def fake_queue() -> FakeQueue:
    return FakeQueue()


@pytest.fixture()
def fake_titiler() -> FakeTiTiler:
    return FakeTiTiler()


def create_user(db, username: str = "alice", password: str = "password123") -> User:
    return main_module.register(UserCreate(username=username, password=password), db=db)


def login_token(db, username: str = "alice", password: str = "password123") -> str:
    token = main_module.login(UserLogin(username=username, password=password), db=db)
    return token.access_token


def authenticated_user(db, username: str = "alice", password: str = "password123") -> User:
    create_user(db, username=username, password=password)
    token = login_token(db, username=username, password=password)
    user_id = main_module.decode_access_token(token)
    return db.get(User, user_id)


def initiate_upload_for_user(db, storage, user: User, display_name: str = "raster.tif"):
    return main_module.initiate_upload(
        UploadInitiateRequest(display_name=display_name),
        user=user,
        db=db,
        storage=storage,
    )


def expire_file(db, file_obj) -> None:
    file_obj.signed_upload_expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()
