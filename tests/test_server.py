"""Exercise MCP discovery and calls in memory, without sockets or an AI model."""

import asyncio
import unittest
from dataclasses import asdict

from mcp import Client

from rmap_tools.diagnostics import server_info
from rmap_tools.server import create_server

TEST_TIMEOUT_SECONDS = 10


class ServerTests(unittest.IsolatedAsyncioTestCase):
    async def test_only_explicitly_registered_tools_are_exposed(self) -> None:
        async with asyncio.timeout(TEST_TIMEOUT_SECONDS):
            async with Client(create_server(), raise_exceptions=True) as client:
                result = await client.list_tools()

        tools = {tool.name: tool for tool in result.tools}
        self.assertEqual(set(tools), {"server_info", "http_header_review"})
        self.assertFalse(tools["server_info"].input_schema.get("required", []))
        self.assertEqual(
            tools["http_header_review"].input_schema["required"], ["response"]
        )
        self.assertIsNotNone(tools["http_header_review"].output_schema)

    async def test_diagnostic_call_returns_structured_identity(self) -> None:
        async with asyncio.timeout(TEST_TIMEOUT_SECONDS):
            async with Client(create_server(), raise_exceptions=True) as client:
                result = await client.call_tool("server_info", {})

        self.assertFalse(result.is_error)
        self.assertEqual(result.structured_content, asdict(server_info()))

    async def test_unregistered_dns_tool_is_rejected(self) -> None:
        async with asyncio.timeout(TEST_TIMEOUT_SECONDS):
            async with Client(create_server(), raise_exceptions=True) as client:
                result = await client.call_tool("dns_enumeration", {})

        self.assertTrue(result.is_error)
        self.assertIsNone(result.structured_content)

    async def test_http_review_selected_capture_retains_uncertainty(self) -> None:
        async with asyncio.timeout(TEST_TIMEOUT_SECONDS):
            async with Client(create_server(), raise_exceptions=True) as client:
                result = await client.call_tool(
                    "http_header_review",
                    {
                        "response": {
                            "evidence_id": "synthetic-mcp-001",
                            "status": 200,
                            "is_https": True,
                            "headers": [],
                        }
                    },
                )

        self.assertFalse(result.is_error)
        data = result.structured_content
        self.assertEqual(data["evidence_id"], "synthetic-mcp-001")
        self.assertFalse(data["capture_complete"])
        self.assertEqual({check["state"] for check in data["checks"]}, {"unknown"})
        self.assertEqual(data["review_items"], [])

    async def test_http_review_rejects_bad_types_and_unknown_fields(self) -> None:
        async with asyncio.timeout(TEST_TIMEOUT_SECONDS):
            async with Client(create_server(), raise_exceptions=True) as client:
                for invalid in ({"status": "200"}, {"url": "https://example.invalid/"}):
                    response = {
                        "evidence_id": "synthetic-mcp-002",
                        "status": 200,
                        "is_https": True,
                        "headers": [],
                    }
                    response.update(invalid)
                    result = await client.call_tool(
                        "http_header_review", {"response": response}
                    )
                    self.assertTrue(result.is_error)
                    self.assertIsNone(result.structured_content)
