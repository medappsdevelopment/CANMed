"""Configure structured logging for the application."""

import logging
import sys

from src.config import settings


def setup_logging() -> logging.Logger:
    root = logging.getLogger("canmed")
    if root.handlers:
        return root
    root.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            "[%(asctime)s] %(levelname)-8s %(name)s  %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    root.addHandler(handler)
    return root


logger = setup_logging()
