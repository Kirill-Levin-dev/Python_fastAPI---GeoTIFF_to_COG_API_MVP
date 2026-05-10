from redis import Redis
from rq import Queue

from app.core.config import get_settings

QUEUE_NAME = "cog-processing"


class RQQueueService:
    def __init__(self) -> None:
        settings = get_settings()
        self.redis = Redis.from_url(settings.redis_url)
        self.queue = Queue(QUEUE_NAME, connection=self.redis)

    def enqueue_cog_processing(self, file_id: str) -> str:
        job = self.queue.enqueue("app.worker.process_cog", file_id, job_id=f"cog-{file_id}")
        return job.id


def get_queue_service() -> RQQueueService:
    return RQQueueService()
