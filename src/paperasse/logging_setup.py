"""Journaux au format JSON sur la sortie standard, faciles à collecter (Loki, CloudWatch...)."""

import json
import logging
import sys
from datetime import UTC, datetime

_CHAMPS_STANDARD = set(logging.makeLogRecord({}).__dict__) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        data = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        # Champs passés avec logger.info("...", extra={...})
        for cle, valeur in record.__dict__.items():
            if cle not in _CHAMPS_STANDARD and not cle.startswith("_"):
                data[cle] = valeur
        if record.exc_info:
            data["exception"] = self.formatException(record.exc_info)
        return json.dumps(data, ensure_ascii=False, default=str)


def setup_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level.upper())
