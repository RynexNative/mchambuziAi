"""Logging setup shared by the API and the worker."""

import logging

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def configure_logging(level: str) -> None:
    """Send structured-ish, single-line logs to stderr at the given level."""
    logging.basicConfig(level=level, format=LOG_FORMAT, force=True)
