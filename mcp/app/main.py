"""Avasara MCP Server.

Exposes opportunity search to Poke and other MCP-compatible clients via
streamable HTTP transport at /mcp. See ../README.md and the design doc at
~/.gstack/projects/apneduniya-avasara/ for context.
"""

import logging
import os

import uvicorn
from mcp.server.fastmcp import FastMCP
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.core.logging import setup_logging
from app.core.observability import init_sentry
from app.tools import search

setup_logging()
logger = logging.getLogger(__name__)
init_sentry()

mcp = FastMCP("avasara")
search.register(mcp)


async def healthz(_request):
    return JSONResponse({"ok": True, "service": "avasara-mcp"})


app = mcp.streamable_http_app()
app.routes.append(Route("/healthz", healthz, methods=["GET"]))


if __name__ == "__main__":
    port = int(os.getenv("MCP_PORT", "8000"))
    logger.info("avasara-mcp starting on 0.0.0.0:%d", port)
    uvicorn.run(app, host="0.0.0.0", port=port)
