# Avasara MCP Server

A Model Context Protocol (MCP) server that exposes Avasara's opportunity search
to Poke ([poke.com](https://poke.com)) and any other MCP-compatible client.

This is a **distribution experiment** — see the design doc at
`~/.gstack/projects/apneduniya-avasara/` for the rationale, kill criterion, and
v2 trigger.

## What It Exposes

Three public, read-only tools:

- `search_opportunities(query, type, location, remote, skills, min_reward, max_reward, deadline, expired, sort_by, currency, limit)`
- `batch_search_opportunities(queries, type, location, remote, skills, limit_per_query)`
- `get_opportunity(slug_or_id)`

Keep `search_opportunities.query` as one string. Use `batch_search_opportunities`
only for a small set of independent searches; it trims, dedupes, and executes at
most five queries.

No auth. No personalization. No bookmarks. Search returns rich public
comparison fields; the detail tool fetches one full public opportunity by id,
slug, or view_link.

## Poke Integration

Integration name: `Avasara Opportunities`

Description: Find high-fit jobs, internships, grants, bounties, hackathons,
scholarships, fellowships, and events from Avasara.

Tags: `Developer`, `Students`, `Productivity`, `Career`, `Grants`

Required MCP server: `https://mcp.useavasara.com/mcp`

Auth default: no auth for public search.

See [mcp/poke/README.md](poke/README.md) for the recipe package and notification
strategy.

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
