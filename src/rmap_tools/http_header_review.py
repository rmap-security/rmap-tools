"""Review supplied HTTP evidence without sockets, files, subprocesses, or AI calls."""

from rmap_tools import __version__
from rmap_tools.http_review_models import (
    HeaderCheck,
    HttpReviewInput,
    HttpReviewResult,
    ReviewItem,
)

REVIEWED_HEADERS = (
    "server",
    "x-powered-by",
    "content-security-policy",
    "x-content-type-options",
    "strict-transport-security",
)
DISCLOSURE_HEADERS = frozenset(("server", "x-powered-by"))
BASE_LIMITATIONS = (
    "Input metadata and capture completeness were not independently verified.",
    "This review covers one supplied response; HEAD metadata may differ from GET.",
    "Header values are untrusted; software identity and versions are not verified.",
    "CSP/HSTS syntax, browser enforcement, and hostname applicability are untested.",
    "Authentication, application behavior, CVEs, and exploitability were not tested.",
    "No compromise probability or security score is calculated.",
)


def http_header_review(response: HttpReviewInput) -> HttpReviewResult:
    """Review captured HTTP headers offline; report uncertainty and review points."""
    complete = (
        response.collection == "complete"
        and not response.headers_truncated
        and not any(header.truncated for header in response.headers)
    )
    checks = [_check_header(name, response, complete) for name in REVIEWED_HEADERS]
    observations = [f"Supplied HTTP response status: {response.status}."]
    observations.extend(
        f"{check.name}: {check.state}; "
        f"retained occurrences: {len(check.header_indices)}."
        for check in checks
    )
    limitations = list(BASE_LIMITATIONS)
    if not complete:
        limitations.append(
            "Capture is selected or truncated; unobserved headers remain unknown."
        )
    if any(header.truncated for header in response.headers):
        limitations.append("Truncated header values were not interpreted.")
    return HttpReviewResult(
        tool_version=__version__,
        evidence_id=response.evidence_id,
        http_status=response.status,
        is_https=response.is_https,
        capture_complete=complete,
        observations=observations,
        checks=checks,
        review_items=_review_items(response, checks),
        limitations=limitations,
    )


def _check_header(
    name: str, response: HttpReviewInput, complete: bool
) -> HeaderCheck:
    indices = [
        index
        for index, header in enumerate(response.headers)
        if header.name.lower() == name
    ]
    if indices:
        state = (
            "present_truncated"
            if any(response.headers[index].truncated for index in indices)
            else "present"
        )
    elif name == "strict-transport-security" and not response.is_https:
        state = "not_applicable"
    else:
        state = "absent" if complete else "unknown"
    return HeaderCheck(name=name, state=state, header_indices=indices)


def _review_items(
    response: HttpReviewInput, checks: list[HeaderCheck]
) -> list[ReviewItem]:
    items = []
    for check in checks:
        if check.name in DISCLOSURE_HEADERS and check.header_indices:
            items.append(
                ReviewItem(
                    code="self_reported_technology",
                    explanation=(
                        f"{check.name} was retained and may disclose technology hints."
                    ),
                    recommendation=(
                        "Review unnecessary disclosure; verify identity separately."
                    ),
                    header_indices=check.header_indices,
                )
            )
        elif check.state == "absent" and check.name not in DISCLOSURE_HEADERS:
            items.append(
                ReviewItem(
                    code="unobserved_browser_policy",
                    explanation=(
                        f"{check.name} was not retained in the declared "
                        "complete response."
                    ),
                    recommendation=(
                        "Review its applicability to browser-facing responses; "
                        "absence alone does not establish a vulnerability."
                    ),
                    header_indices=[],
                )
            )
        if len(check.header_indices) > 1 and check.name not in DISCLOSURE_HEADERS:
            items.append(
                ReviewItem(
                    code="repeated_policy_header",
                    explanation=(
                        f"Multiple {check.name} occurrences were retained separately."
                    ),
                    recommendation=(
                        "Verify header-specific browser handling and intended policy."
                    ),
                    header_indices=check.header_indices,
                )
            )
        if check.name == "x-content-type-options":
            item = _review_nosniff(response, check)
            if item is not None:
                items.append(item)
        if (
            check.name == "strict-transport-security"
            and check.header_indices
            and not response.is_https
        ):
            items.append(
                ReviewItem(
                    code="hsts_over_http",
                    explanation=(
                        "Browsers ignore HSTS headers received over plain HTTP."
                    ),
                    recommendation=(
                        "Review HSTS on the intended HTTPS hostname separately."
                    ),
                    header_indices=check.header_indices,
                )
            )
    return items


def _review_nosniff(
    response: HttpReviewInput, check: HeaderCheck
) -> ReviewItem | None:
    if check.state != "present" or len(check.header_indices) != 1:
        return None
    value = response.headers[check.header_indices[0]].value.strip().lower()
    if value == "nosniff":
        return None
    return ReviewItem(
        code="unrecognized_nosniff_value",
        explanation="The retained X-Content-Type-Options value is not nosniff.",
        recommendation=(
            "Verify the intended MIME handling; browser behavior was not tested."
        ),
        header_indices=check.header_indices,
    )
