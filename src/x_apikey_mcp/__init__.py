"""Official Model Context Protocol (MCP) Server for X-APIKEY (https://x-apikey.com)."""

from __future__ import annotations

__version__ = "0.1.0"
__all__ = ["__version__", "main"]


def main() -> int:
    from .server import main as _server_main

    return _server_main()
