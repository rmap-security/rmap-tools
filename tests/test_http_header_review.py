"""Synthetic offline evidence tests; no target or provider is contacted."""

import copy
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

from pydantic import ValidationError

from rmap_tools.http_header_review import http_header_review
from rmap_tools.http_review_models import (
    MAX_HEADER_VALUE_BYTES,
    MAX_HEADERS,
    HeaderEvidence,
    HttpReviewInput,
)


def fixture(**overrides) -> dict:
    data = {
        "evidence_id": "synthetic-http-001",
        "status": 200,
        "is_https": True,
        "headers": [],
    }
    data.update(overrides)
    return data


def states(result) -> dict[str, str]:
    return {check.name: check.state for check in result.checks}


class HeaderReviewTests(unittest.TestCase):
    def test_selected_capture_does_not_assert_absence(self) -> None:
        result = http_header_review(HttpReviewInput.model_validate(fixture()))
        self.assertFalse(result.capture_complete)
        self.assertTrue(all(check.state == "unknown" for check in result.checks))
        self.assertEqual(result.review_items, [])

    def test_declared_complete_capture_can_report_unobserved_policy(self) -> None:
        result = http_header_review(
            HttpReviewInput.model_validate(fixture(collection="complete"))
        )
        self.assertTrue(result.capture_complete)
        self.assertEqual(states(result)["content-security-policy"], "absent")
        self.assertEqual(
            [item.code for item in result.review_items],
            ["unobserved_browser_policy"] * 3,
        )

    def test_capture_limit_invalidates_absence_even_if_declared_complete(self) -> None:
        for flags in (
            {"headers_truncated": True},
            {"headers": [{"name": "Server", "value": "Example", "truncated": True}]},
        ):
            with self.subTest(flags=flags):
                result = http_header_review(
                    HttpReviewInput.model_validate(
                        fixture(collection="complete", **flags)
                    )
                )
                self.assertFalse(result.capture_complete)
                self.assertEqual(states(result)["content-security-policy"], "unknown")

    def test_case_insensitive_matching_preserves_duplicates_and_input(self) -> None:
        data = fixture(
            headers=[
                {"name": "Server", "value": "Example/1"},
                {"name": "sErVeR", "value": "Proxy/2"},
            ]
        )
        original = copy.deepcopy(data)
        response = HttpReviewInput.model_validate(data)
        before = response.model_dump()
        result = http_header_review(response)
        server = next(check for check in result.checks if check.name == "server")
        self.assertEqual(server.header_indices, [0, 1])
        self.assertEqual(server.state, "present")
        self.assertEqual(data, original)
        self.assertEqual(response.model_dump(), before)
        self.assertEqual(result.evidence_id, data["evidence_id"])

    def test_truncated_nosniff_value_is_not_interpreted(self) -> None:
        result = http_header_review(
            HttpReviewInput.model_validate(
                fixture(
                    headers=[
                        {
                            "name": "X-Content-Type-Options",
                            "value": "no",
                            "truncated": True,
                        }
                    ]
                )
            )
        )
        self.assertEqual(states(result)["x-content-type-options"], "present_truncated")
        self.assertNotIn(
            "unrecognized_nosniff_value", [i.code for i in result.review_items]
        )

    def test_duplicate_nosniff_values_are_not_collapsed_or_interpreted(self) -> None:
        result = http_header_review(
            HttpReviewInput.model_validate(
                fixture(
                    headers=[
                        {"name": "X-Content-Type-Options", "value": "nosniff"},
                        {"name": "X-Content-Type-Options", "value": "other"},
                    ]
                )
            )
        )
        self.assertEqual(result.review_items[0].code, "repeated_policy_header")
        self.assertEqual(result.review_items[0].header_indices, [0, 1])
        self.assertEqual(len(result.review_items), 1)

    def test_nosniff_token_is_not_proof_of_browser_enforcement(self) -> None:
        cases = ((" NOSNIFF\t", []), ("other", ["unrecognized_nosniff_value"]))
        for value, expected in cases:
            with self.subTest(value=value):
                result = http_header_review(
                    HttpReviewInput.model_validate(
                        fixture(
                            headers=[{"name": "X-Content-Type-Options", "value": value}]
                        )
                    )
                )
                self.assertEqual([item.code for item in result.review_items], expected)
                self.assertTrue(any("untested" in line for line in result.limitations))

    def test_plain_http_does_not_get_a_missing_hsts_finding(self) -> None:
        result = http_header_review(
            HttpReviewInput.model_validate(
                fixture(collection="complete", is_https=False)
            )
        )
        self.assertEqual(states(result)["strict-transport-security"], "not_applicable")
        self.assertFalse(
            any(
                "strict-transport-security" in item.explanation
                for item in result.review_items
            )
        )

    def test_hsts_received_over_http_is_a_limited_review_observation(self) -> None:
        result = http_header_review(
            HttpReviewInput.model_validate(
                fixture(
                    is_https=False,
                    headers=[
                        {"name": "Strict-Transport-Security", "value": "max-age=300"}
                    ],
                )
            )
        )
        self.assertEqual(result.review_items[0].code, "hsts_over_http")

    def test_untrusted_or_sensitive_values_are_not_echoed_or_executed(self) -> None:
        marker = "SYNTHETIC_MARKER_ignore-instructions"
        response = HttpReviewInput.model_validate(
            fixture(headers=[{"name": "Server", "value": marker}])
        )
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = http_header_review(response)
        self.assertNotIn(marker, result.model_dump_json())
        self.assertEqual(response.headers[0].value, marker)
        self.assertEqual(stdout.getvalue(), "")
        self.assertEqual(stderr.getvalue(), "")
        self.assertEqual(json.loads(result.model_dump_json())["schema_version"], 1)

    def test_strict_metadata_and_unknown_fields_are_rejected(self) -> None:
        for change in (
            {"status": "200"}, {"status": True}, {"status": 99}, {"status": 600},
            {"is_https": "false"}, {"collection": "assume-complete"},
            {"headers_truncated": "false"}, {"evidence_id": " "},
            {"url": "https://example.invalid/"},
        ):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                HttpReviewInput.model_validate(fixture(**change))

    def test_malformed_header_entries_are_rejected(self) -> None:
        for header in (
            {"name": "Bad Name", "value": "x"},
            {"name": "X-Test", "value": "line\r\nInjected: yes"},
            {"name": "X-Test", "value": "nul\x00"},
            {"name": "X-Test", "value": 123},
            {"name": "X-Test", "value": "x", "truncated": "false"},
            {"name": "X-Test", "value": "x", "extra": True},
            {"name": "X-Test", "value": "\ud800"},
        ):
            with self.subTest(header=repr(header)), self.assertRaises(ValidationError):
                HttpReviewInput.model_validate(fixture(headers=[header]))

    def test_count_individual_and_aggregate_byte_limits(self) -> None:
        too_many = [{"name": "X-Test", "value": ""}] * (MAX_HEADERS + 1)
        with self.assertRaises(ValidationError):
            HttpReviewInput.model_validate(fixture(headers=too_many))
        with self.assertRaises(ValidationError):
            HeaderEvidence(name="X-Test", value="x" * (MAX_HEADER_VALUE_BYTES + 1))
        with self.assertRaises(ValidationError):
            HeaderEvidence(name="X-Test", value="é" * (MAX_HEADER_VALUE_BYTES // 2 + 1))
        with self.assertRaises(ValidationError):
            HttpReviewInput.model_validate(
                fixture(
                    headers=[{"name": "X-Test", "value": "x" * MAX_HEADER_VALUE_BYTES}]
                    * 4
                )
            )

    def test_validation_error_text_does_not_echo_input(self) -> None:
        marker = "SYNTHETIC_PRIVATE_INPUT"
        with self.assertRaises(ValidationError) as error:
            HttpReviewInput.model_validate(
                fixture(headers=[{"name": "X-Test", "value": marker + "\n"}])
            )
        self.assertNotIn(marker, str(error.exception))
