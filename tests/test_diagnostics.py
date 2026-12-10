"""Check that local metadata is serializable and keeps protocol streams clean."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import asdict

from rmap_tools.diagnostics import server_info


class DiagnosticTests(unittest.TestCase):
    def test_metadata_is_structured_without_stdout_or_stderr(self) -> None:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            data = asdict(server_info())
            encoded = json.dumps(data)

        self.assertEqual(stdout.getvalue(), "")
        self.assertEqual(stderr.getvalue(), "")
        self.assertEqual(json.loads(encoded), data)
        self.assertIsInstance(data["name"], str)
        self.assertTrue(data["name"])
        self.assertIsInstance(data["version"], str)
        self.assertTrue(data["version"])
