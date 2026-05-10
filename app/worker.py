from app.core.config import get_settings
from app.persistence.database import SessionLocal
from app.services.processing.service import process_cog_file
from app.services.raster.cog import generate_cog
from app.services.storage.minio import MinioStorage


def process_cog(file_id: str) -> None:
    db = SessionLocal()
    try:
        settings = get_settings()
        storage = MinioStorage()
        process_cog_file(file_id, db, storage, settings, generate_cog)
    finally:
        db.close()


def main() -> None:
    from redis import Redis
    from rq import Queue, Worker

    settings = get_settings()
    connection = Redis.from_url(settings.redis_url)
    worker = Worker([Queue("cog-processing", connection=connection)], connection=connection)
    worker.work()


if __name__ == "__main__":
    main()
