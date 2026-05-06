# Avasara MCP Server

A Model Context Protocol (MCP) server that exposes Avasara's opportunity search
to Poke ([poke.com](https://poke.com)) and any other MCP-compatible client.

This is a **distribution experiment** — see the design doc at
`~/.gstack/projects/apneduniya-avasara/` for the rationale, kill criterion, and
v2 trigger.

## What it exposes (v1)

One tool: `search_opportunities(query, type, location, remote, sort_by, limit)`.

No auth. No personalization. No bookmarks. v1 is the smallest possible thing
that lets us learn whether anyone wants this on Poke.

## How Poke users install it

1. Open Poke → Settings → Integrations → Add Custom MCP Server.
2. Enter the URL: `https://mcp.useavasara.com/mcp`.
3. Done. Ask Poke things like *"find me Web3 grants"* or *"any remote ML jobs?"*.

## Local dev

```bash
cd mcp
pip install -r requirements.txt
AVASARA_API_BASE_URL=http://localhost:8000 python app/main.py
```

Then point an MCP inspector at `http://localhost:8000/mcp`:

```bash
npx @modelcontextprotocol/inspector
```

## Production

Deployed alongside the rest of the Avasara stack via `docker-compose.prod.yml`.
Traefik routes `mcp.useavasara.com` → this container's port 8000 with HTTPS via
Let's Encrypt.

## Kill criterion (week 2)

See design doc P7. Three concrete thresholds, all measured by SQL queries
against the `mcp_query_events` table populated by every tool call. If all three
aren't met by Day 14, this directory and the compose row are deleted.
