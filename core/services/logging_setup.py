from __future__ import annotations
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import re

_SECRET_PATTERNS = (
    re.compile(r"(?i)(sk-[A-Za-z0-9_-]{12,})"),
    re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._~+/-]+=*"),
    re.compile(r"(?i)(api[_-]?key\s*[=:]\s*)[^\s,;]+"),
)

class SecretRedactionFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        for pattern in _SECRET_PATTERNS:
            if pattern.groups == 1:
                message = pattern.sub("[REDACTED]", message)
            else:
                message = pattern.sub(r"\1[REDACTED]", message)
        record.msg = message
        record.args = ()
        return True

def configure_logging(log_path: Path, *, level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger("jarvis")
    logger.setLevel(level)
    logger.propagate = False
    if logger.handlers:
        return logger
    log_path.parent.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    file_handler = RotatingFileHandler(log_path, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    file_handler.setFormatter(formatter)
    file_handler.addFilter(SecretRedactionFilter())
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    console.addFilter(SecretRedactionFilter())
    logger.addHandler(file_handler)
    logger.addHandler(console)
    return logger
