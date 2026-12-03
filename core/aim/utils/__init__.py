from __future__ import annotations

from datetime import UTC, datetime


def utc_now() -> str:
    """Return current UTC time as ISO format string."""
    return datetime.now(UTC).isoformat()


CREDENTIAL_PARTS_COUNT = 3
CREDENTIAL_PREFIX_LENGTH = 8
SNIPPET_MAX_LENGTH = 200
