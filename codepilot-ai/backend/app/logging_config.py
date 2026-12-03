import logging
import re
from typing import Any

# Regular expression patterns for sensitive data that should never appear in logs
SENSITIVE_PATTERNS = [
    # GitHub Tokens
    (re.compile(r"ghp_[A-Za-z0-9_]{20,}", re.IGNORECASE), "ghp_[REDACTED]"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{20,}", re.IGNORECASE), "github_pat_[REDACTED]"),
    # LeetCode Cookies & Tokens
    (re.compile(r"(LEETCODE_SESSION=)[^;\s]+", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"(csrftoken=)[^;\s]+", re.IGNORECASE), r"\1[REDACTED]"),
    # Authorization Headers
    (re.compile(r"(Authorization:\s*Bearer\s+)[A-Za-z0-9_\-\.]+", re.IGNORECASE), r"\1[REDACTED]"),
    # Encrypted Secrets
    (re.compile(r"enc:v1:[A-Za-z0-9_\-=]+"), "enc:v1:[REDACTED]"),
    # JSON field values for known secret keys
    (re.compile(r'("?(?:token|session|csrftoken|agent_api_key|password|secret)"?\s*:\s*)"[^"]+"', re.IGNORECASE), r'\1"[REDACTED]"'),
]


class CredentialRedactingFilter(logging.Filter):
    """Logging filter that redacts API keys, cookies, tokens and credentials."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = self.redact(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {k: self.redact(v) if isinstance(v, str) else v for k, v in record.args.items()}
            elif isinstance(record.args, tuple):
                record.args = tuple(self.redact(a) if isinstance(a, str) else a for a in record.args)
        return True

    @classmethod
    def redact(cls, text: str) -> str:
        if not text:
            return text
        result = text
        for pattern, replacement in SENSITIVE_PATTERNS:
            result = pattern.sub(replacement, result)
        return result


def setup_logging(app_env: str = "production", log_level: str = "INFO") -> None:
    """Configure application-wide logging with credential redaction."""
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # Format
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] [%(name)s]: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    redacting_filter = CredentialRedactingFilter()

    # Apply filter to existing handlers or configure console handler
    if not root_logger.handlers:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.addFilter(redacting_filter)
        root_logger.addHandler(console_handler)
    else:
        for handler in root_logger.handlers:
            handler.setFormatter(formatter)
            handler.addFilter(redacting_filter)

    # Ensure uvicorn and fastapi loggers also use the redacting filter
    for logger_name in ("uvicorn", "uvicorn.access", "uvicorn.error", "fastapi", "codepilot"):
        log = logging.getLogger(logger_name)
        log.addFilter(redacting_filter)
