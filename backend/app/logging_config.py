"""Structured logging configuration (never logs API keys or raw secrets)."""

import logging
import sys


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Configure root application logger once and return app logger."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    root = logging.getLogger()
    if not root.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        root.addHandler(handler)
    root.setLevel(numeric_level)
    return logging.getLogger("budget_rag")
