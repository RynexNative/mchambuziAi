"""Worker entrypoint: `python -m app.workers.run`."""

import logging

from rq import SimpleWorker

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.embeddings import get_embedder
from app.workers.queue import ANALYSIS_QUEUE, INGESTION_QUEUE, get_queue, get_redis

logger = logging.getLogger(__name__)


def preload_embedder() -> None:
    """Load the embedding model once, when the worker starts (LaBSE takes about 15 seconds).

    If loading fails (no network yet), jobs load the model themselves and report the error.
    """
    try:
        embedder = get_embedder(get_settings())
    except Exception:
        logger.exception("could not preload the embedding model; jobs will load it themselves")
        return
    logger.info("embedding model ready: %s @ %s", embedder.model_name, embedder.model_version)


def main() -> None:
    """Start an RQ worker; ingestion jobs come first because they are short.

    SimpleWorker runs jobs in this process instead of a forked child per job. A forked child
    would throw the loaded model away after every job, and torch deadlocks when it runs in a
    child forked after the model was loaded (measured: the embedding job hung at 0% CPU).
    Job timeouts still apply. A job that crashes the process stops the worker, and Docker
    restarts it.
    """
    configure_logging(get_settings().log_level)
    preload_embedder()
    queues = [get_queue(INGESTION_QUEUE), get_queue(ANALYSIS_QUEUE)]
    SimpleWorker(queues, connection=get_redis()).work()


if __name__ == "__main__":
    main()
