# Poke Integration Strategy

## MCP Surface

Keep `search_opportunities.query` as `str | None`. Agents work best with a
single search string plus filter arrays such as `skills`.

Use `batch_search_opportunities` for explicit parallel search:

```python
batch_search_opportunities(
    queries=["remote rust jobs", "solana grants"],
    type=None,
    location=None,
    remote=False,
    skills=["rust", "solana"],
    limit_per_query=5,
)
```

It returns:

```json
{
  "results_by_query": [
    {
      "query": "remote rust jobs",
      "results": []
    }
  ]
}
```

Use `get_opportunity(slug_or_id)` unchanged as the detail/fetch tool.

## Notifications

Poke plus MCP can do recurring checks, but MCP alone does not push instantly from
Avasara. Treat MCP as pull/search and the Poke API as push/notify ASAP.

Tier 1: no-code recurring automation.

- User installs `Opportunity Scout by Avasara`.
- Poke checks Avasara on a schedule through MCP.
- Poke sends a text only when new high-fit opportunities appear.

Tier 2: true Avasara push to Poke.

- User creates a V2 Poke API key in Kitchen.
- Avasara stores the credential in an encrypted credentials store, not directly
  in `users_profiles.opportunity_delivery_channel`.
- Add `poke` as a notifier delivery channel only after secure credential storage
  and revoke/disconnect flows exist.
- When the ranker emits a high-fit notification intent, notifier posts to
  `POST https://poke.com/api/v1/inbound/api-message`.
- Include structured opportunity data: title, company, type, reward, deadline,
  matched skills, why it matches, and `view_link`.
- Add tracking params: `source=poke`, `notification_id`, and `opportunity_id`.

Respect Avasara's existing rate limit, notification budget, and frequency
preferences before calling the Poke API.

Recommended payload shape:

```json
{
  "message": "Avasara found a high-fit opportunity. Notify me only if this is worth acting on, and use my connected integrations if follow-up is needed.",
  "source": "avasara",
  "notification_id": "notif_123",
  "opportunity": {
    "id": 42,
    "title": "Backend Engineer",
    "company": "Example Labs",
    "type": "job",
    "reward": "$180,000",
    "deadline": "2026-06-01T00:00:00Z",
    "matched_skills": ["Python", "Kubernetes"],
    "why_it_matches": "Strong match on backend, cloud, and remote preferences.",
    "view_link": "https://useavasara.com/opportunities/backend-engineer?source=poke&notification_id=notif_123&opportunity_id=42"
  }
}
```

## References

- Poke MCP docs: https://interaction.mintlify.dev/docs/developers/integrations/mcp-in-poke
- Poke recipes docs: https://poke.com/docs/creating-recipes
- Poke API docs: https://poke.com/docs/api
- Poke quick start: https://poke.com/docs/developers/integrations/quick-start
- MCP tool spec: https://modelcontextprotocol.io/specification/draft/server/tools
- OpenAI MCP connector guidance: https://platform.openai.com/docs/mcp/
