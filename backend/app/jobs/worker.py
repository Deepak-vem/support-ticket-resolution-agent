from redis import Redis
from rq import Worker, Queue

from app.core.config import settings


if __name__ == "__main__":
    redis_conn = Redis.from_url(settings.redis_url)
    worker = Worker([Queue("default", connection=redis_conn)], connection=redis_conn)
    worker.work(with_scheduler=True)
