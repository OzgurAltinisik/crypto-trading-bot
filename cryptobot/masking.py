"""Keeps the Telegram token out of the logs and the database: network errors carry the whole address, and the token is part of it."""
from __future__ import annotations

import logging
import re

TOKEN = re.compile(r"(?<!\d)\d{6,12}(?::|%3A)[A-Za-z0-9_-]{30,}")


def mask(text: str) -> str:
    return TOKEN.sub("***", text)


class MaskingFormatter(logging.Formatter):
    """Works on the finished line, so tracebacks are covered as well."""

    def format(self, record: logging.LogRecord) -> str:
        return mask(super().format(record))
