import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

log_directory = Path.home() / "Library" / "Logs" / "PaperBridge"

log_directory.mkdir(parents=True, exist_ok=True)

log_file = log_directory / "paperbridge.log"

logger = logging.getLogger("PaperBridge")
logger.setLevel(logging.INFO)
logger.propagate = False

formatter = logging.Formatter(
    "%(asctime)s | %(levelname)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
)

if not logger.handlers:
    file_handler = RotatingFileHandler(
        log_file, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )

    file_handler.setFormatter(formatter)

    logger.addHandler(file_handler)

    if sys.stderr.isatty():
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
