"""Bounded HTTP evidence and review results, independent of MCP transport."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_HEADERS = 32
MAX_HEADER_NAME_CHARS = 256
MAX_HEADER_VALUE_BYTES = 4096
MAX_TOTAL_HEADER_BYTES = 16384
MAX_EVIDENCE_ID_CHARS = 128
HEADER_NAME_PATTERN = r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$"


class StrictRecord(BaseModel):
    """Reject unknown fields and coercion; avoid input values in error strings."""

    model_config = ConfigDict(
        extra="forbid", strict=True, frozen=True, hide_input_in_errors=True
    )


class HeaderEvidence(StrictRecord):
    """One retained header occurrence; duplicate names remain separate entries."""

    name: str = Field(
        min_length=1, max_length=MAX_HEADER_NAME_CHARS, pattern=HEADER_NAME_PATTERN
    )
    value: str = Field(max_length=MAX_HEADER_VALUE_BYTES)
    truncated: bool = False

    @field_validator("value")
    @classmethod
    def validate_value(cls, value: str) -> str:
        if any((ord(char) < 32 and char != "\t") or ord(char) == 127 for char in value):
            raise ValueError("Header values must not contain control characters")
        try:
            encoded = value.encode("utf-8")
        except UnicodeEncodeError:
            raise ValueError("Header values must be valid UTF-8 text") from None
        if len(encoded) > MAX_HEADER_VALUE_BYTES:
            raise ValueError("Header value exceeds the byte limit")
        return value


class HttpReviewInput(StrictRecord):
    """Supplied response metadata with declared capture completeness."""

    evidence_id: str = Field(
        min_length=1,
        max_length=MAX_EVIDENCE_ID_CHARS,
        pattern=r"^[A-Za-z0-9._:-]+$",
    )
    status: int = Field(ge=100, le=599)
    is_https: bool
    headers: list[HeaderEvidence] = Field(max_length=MAX_HEADERS)
    collection: Literal["selected", "complete"] = "selected"
    headers_truncated: bool = False

    @field_validator("headers")
    @classmethod
    def validate_total_size(cls, headers: list[HeaderEvidence]) -> list[HeaderEvidence]:
        total = sum(
            len(header.name.encode("ascii")) + len(header.value.encode("utf-8")) + 4
            for header in headers
        )
        if total > MAX_TOTAL_HEADER_BYTES:
            raise ValueError("Supplied headers exceed the total byte limit")
        return headers


class HeaderCheck(StrictRecord):
    """A presence observation with zero-based references into the supplied headers."""

    name: str
    state: Literal[
        "present", "present_truncated", "absent", "unknown", "not_applicable"
    ]
    header_indices: list[int]


class ReviewItem(StrictRecord):
    """A defensive review suggestion; no confirmed vulnerability or severity score."""

    code: str
    explanation: str
    recommendation: str
    header_indices: list[int]


class HttpReviewResult(StrictRecord):
    schema_version: Literal[1] = 1
    tool_id: Literal["http_header_review"] = "http_header_review"
    tool_version: str
    evidence_id: str
    http_status: int
    is_https: bool
    capture_complete: bool
    observations: list[str]
    checks: list[HeaderCheck]
    review_items: list[ReviewItem]
    limitations: list[str]
