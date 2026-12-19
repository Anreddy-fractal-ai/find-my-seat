import logging
import os
from logging.handlers import RotatingFileHandler


LOG_DIRECTORY = "logs"
LOG_FILE = os.path.join(LOG_DIRECTORY, "application.log")

os.makedirs(LOG_DIRECTORY, exist_ok=True)


def setup_logging():

    logger = logging.getLogger("support_ticket")

    logger.setLevel(logging.INFO)

    if not logger.handlers:

        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )

        file_handler = RotatingFileHandler(
            LOG_FILE,
            maxBytes=5 * 1024 * 1024,
            backupCount=3
        )

        file_handler.setFormatter(formatter)

        logger.addHandler(file_handler)

    return logger


logger = setup_logging()