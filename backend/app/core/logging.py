import logging
from typing import Any


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(f"cyberalerta.{name}")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))
        logger.addHandler(handler)
    return logger


def structured_log(
    logger: logging.Logger,
    event: str,
    *,
    level: int = logging.INFO,
    **kwargs: Any,
) -> None:
    parts = [f"event={event}"]
    for key, value in kwargs.items():
        parts.append(f"{key}={value}")
    logger.log(level, " ".join(parts))
