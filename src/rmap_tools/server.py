"""Register approved tools and run the local MCP transport."""

from mcp.server import MCPServer

from rmap_tools import SERVER_NAME, __version__
from rmap_tools.diagnostics import server_info
from rmap_tools.http_header_review import http_header_review


def create_server() -> MCPServer:
    """Build the explicitly registered offline tools without starting a transport."""
    server = MCPServer(SERVER_NAME, version=__version__)
    server.tool()(server_info)
    server.tool()(http_header_review)
    return server


def main() -> None:
    """Serve MCP on standard streams; reserve stdout for protocol messages."""
    create_server().run(transport="stdio")
