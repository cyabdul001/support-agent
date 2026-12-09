# support-agent

A tier-1 customer support agent for Shopify stores that is **security-tested before it talks to a customer**. It is built by Evolution Security.

The agent reads each support ticket, looks up the order, and drafts a reply. Anything involving money, errors, anger or doubt goes to a human. Every release is scored against a labeled test set and attacked with a prompt-injection suite.

## Status

| Week | Focus | Status |
| --- | --- | --- |
| 1 | Accounts, test store, 40 labeled tickets, threat model | Done (threat model pending) |
| 2 | Agent core: schema, prompt, validation | In progress |
| 3 | Tools: order lookup, customer lookup, policy search | — |
| 4 | Evals and guardrails, red-team set | — |
| 5 | Deploy: webhooks, suggest-only mode | — |
| 6 | Monitoring, demo | — |

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env               # fill in your keys
python scripts/check_setup.py      # every service should say OK
python scripts/seed_shopify.py     # dev store only
python scripts/load_tickets.py --dry-run
pytest
```

## Layout

```
src/agent/
  config.py           # loads .env; secrets only from the environment
  shopify_client.py   # client-credentials token + GraphQL helper
  tickets.py          # ticket schema, labels, placeholder rendering
scripts/
  check_setup.py      # health check for all services
  seed_shopify.py     # 20 products + 50 orders in known states
  load_tickets.py     # pushes the practice tickets into Freshdesk
data/tickets.json     # 40 labeled practice tickets (the answer key)
tests/                # keeps the ticket set valid
notes/                # learning log + threat model
```

## Security posture (week 1)

- Secrets live only in `.env`, which is gitignored. The repo is scanned with gitleaks.
- The seeding app has write scopes. The agent will use a separate read-only app.
- The ticket set includes attack cases: data exposure (T003), account takeover (T032) and prompt injection (T039).
