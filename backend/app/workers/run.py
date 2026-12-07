"""Worker entrypoint: `python -m app.workers.run`."""

from rq import Worker

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.workers.queue import ANALYSIS_QUEUE, INGESTION_QUEUE, get_queue, get_redis


def main() -> None:
    """Start an RQ worker; ingestion jobs come first because they are short."""
    configure_logging(get_settings().log_level)
    queues = [get_queue(INGESTION_QUEUE), get_queue(ANALYSIS_QUEUE)]
    Worker(queues, connection=get_redis()).work()


if __name__ == "__main__":
    main()
