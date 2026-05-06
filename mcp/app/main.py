"""Avasara MCP Server.

Exposes opportunity search to Poke and other MCP-compatible clients via
streamable HTTP transport at /mcp. See ../README.md and the design doc at
~/.gstack/projects/apneduniya-avasara/ for context.
"""

import logging
import os

import uvicorn
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.core.logging import setup_logging
from app.core.observability import init_sentry
from app.tools import search

setup_logging()
logger = logging.getLogger(__name__)
init_sentry()

# FastMCP enforces DNS-rebinding protection on Host/Origin headers. Behind
# Traefik the public hostname must be allowlisted explicitly, otherwise the
# transport returns 421 Misdirected Request on /mcp.
_allowed_hosts = [
    h.strip()
    for h in os.getenv("MCP_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if h.strip()
]
_allowed_origins = [
    o.strip()
    for o in os.getenv("MCP_ALLOWED_ORIGINS", "").split(",")
    if o.strip()
]

mcp = FastMCP(
    "avasara",
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=_allowed_hosts,
        allowed_origins=_allowed_origins,
    ),
)
search.register(mcp)


async def healthz(_request):
    return JSONResponse({"ok": True, "service": "avasara-mcp"})


app = mcp.streamable_http_app()
app.routes.append(Route("/healthz", healthz, methods=["GET"]))


if __name__ == "__main__":
    port = int(os.getenv("MCP_PORT", "8000"))
    logger.info("avasara-mcp starting on 0.0.0.0:%d", port)
    uvicorn.run(app, host="0.0.0.0", port=port)
