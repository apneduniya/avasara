# Poke Integration Package

This directory contains the Poke-facing integration metadata and starter recipe
for Avasara's public MCP server.

## Integration

- Name: `Avasara Opportunities`
- Description: Find high-fit jobs, internships, grants, bounties, hackathons,
  scholarships, fellowships, and events from Avasara.
- Tags: `Developer`, `Students`, `Productivity`, `Career`, `Grants`
- Required integration: Avasara MCP server at `https://mcp.useavasara.com/mcp`
- Auth default: no auth for public search

## Server Instructions

The MCP server exposes these instructions directly through FastMCP:

- Use `search_opportunities` for broad discovery.
- Use `batch_search_opportunities` only when comparing several distinct searches.
- Use `get_opportunity` before answering detailed eligibility, deadline, reward,
  or application requirement questions.
- Prefer 3-7 results unless the user asks for more.
- Use the user's Poke context for skills, location, currency, schedule, and
  career goals.
- Never invent deadlines, rewards, eligibility, application requirements, or
  links.
- If the user asks for alerts, offer recurring Poke checks with Avasara MCP, or
  Avasara push notifications via Poke API setup when available.

## Recipes

The first recipe is
[Opportunity Scout by Avasara](recipes/opportunity-scout-by-avasara.json).

Create additional recipes later:

- `Web3 Bounty Hunter`
- `Grant Radar`
- `Hackathon Finder`
- `Remote Job Watch`
- `Student Fellowship Scout`

## Notifications

MCP is the pull/search surface. It is enough for Poke conversations and recurring
automations, but it is not true instant push from Avasara.

Tier 1 is no-code recurring automation: Poke checks Avasara hourly, daily, or
weekly through MCP and only messages when new high-fit opportunities appear.

Tier 2 is true Avasara push to Poke: the user creates a V2 Poke API key in
Kitchen, Avasara stores it in a secure credentials store, and the notifier posts
high-fit notification intents to `POST https://poke.com/api/v1/inbound/api-message`.
Do not store Poke API keys directly in the existing profile JSON.
