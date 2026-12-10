"""Local server metadata; no assessment or network operations."""

from dataclasses import dataclass

from rmap_tools import SERVER_NAME, __version__


@dataclass(frozen=True)
class ServerInfo:
    """Identity returned by the diagnostic tool, not a security finding."""

    name: str
    version: str


def server_info() -> ServerInfo:
    """Return this server's name and version; perform no assessment."""
    return ServerInfo(name=SERVER_NAME, version=__version__)
