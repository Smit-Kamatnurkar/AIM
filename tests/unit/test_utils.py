from __future__ import annotations

from core.aim.utils import (
    CREDENTIAL_PARTS_COUNT,
    CREDENTIAL_PREFIX_LENGTH,
    SNIPPET_MAX_LENGTH,
    utc_now,
)


class TestUtils:
    def test_utc_now_returns_string(self):
        result = utc_now()
        assert isinstance(result, str)
        assert "T" in result

    def test_utc_now_format(self):
        result = utc_now()
        # Should be ISO format with timezone
        assert result.endswith("+00:00") or result.endswith("Z")

    def test_constants(self):
        expected_parts = 3
        expected_prefix = 8
        expected_snippet = 200
        assert expected_parts == CREDENTIAL_PARTS_COUNT
        assert expected_prefix == CREDENTIAL_PREFIX_LENGTH
        assert expected_snippet == SNIPPET_MAX_LENGTH
