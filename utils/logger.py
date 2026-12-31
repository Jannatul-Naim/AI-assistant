import logging

from config import DEBUG, LOG_DIR


LOG_FILE = LOG_DIR / "assistant.log"


def setup_logger():

    # Libraries only log warnings: their debug output can contain private data.
    logging.basicConfig(
        level=logging.WARNING,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.FileHandler(
                LOG_FILE,
                encoding="utf-8"
            ),
            logging.StreamHandler()
        ]
    )


def get_logger(name):

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG if DEBUG else logging.INFO)

    return logger
