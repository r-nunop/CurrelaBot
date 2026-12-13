import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from currelabot.config import DATA_DIR


def setup_logging( log_f: Path = DATA_DIR / "currelabot.log", cmd_level: int = logging.INFO, f_level: int = logging.DEBUG) ->logging.Logger:

    log_f.parent.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(min(cmd_level, f_level))

    if root_logger.handlers:
        return root_logger

    cmd_handler = logging.StreamHandler()
    cmd_handler.setLevel(cmd_level)
    cmd_formatter = logging.Formatter("%(levelname)s: %(messages)s")
    cmd_handler.setFormatter(cmd_formatter)

    file_handler = RotatingFileHandler(
        filename=log_f,
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8"
    )
    file_handler.setLevel(f_level)
    file_formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(file_formatter)

    root_logger.addHandler(cmd_handler)
    root_logger.addHandler(file_handler)

    return root_logger
