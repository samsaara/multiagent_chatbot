import logging
from pathlib import Path

def get_logger(LOG_LEVEL="INFO"):
    LOG_PATH = Path("logs.log")
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")

    log = logging.Logger("chatbot")
    log.setLevel(LOG_LEVEL)

    file_handler = logging.FileHandler(LOG_PATH)
    file_handler.setLevel(LOG_LEVEL)
    file_handler.setFormatter(formatter)

    log.addHandler(file_handler)

    return log


log = get_logger("DEBUG")

DATA_UPLOAD_PATH = Path('/tmp/cleaned.csv')