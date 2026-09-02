import logging

from config import LOG_DIR


LOG_FILE = LOG_DIR / "assistant.log"


def setup_logger(debug=False):

    level = logging.DEBUG if debug else logging.INFO

    logging.basicConfig(
        level=level,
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

    return logging.getLogger(name)