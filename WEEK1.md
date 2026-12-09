# Week 1 — Accounts, fake data, first security habits

**Goal:** by Friday, your Shopify dev store has 20 products and 50 orders, Freshdesk has 40 realistic tickets that reference those orders, every service passes `check_setup.py`, and the repo is on GitHub with no secrets in it.

**Time:** 5 sessions of about 2 hours each. Each session = **Learn** (30–40 min) then **Build** (the rest). Write 3–5 lines in `notes/learning-log.md` at the end of every session.

---

## Day 1 — Shopify API access

**Learn**
- How the Shopify Admin **GraphQL** API works: one endpoint, queries read and mutations write, and problems come back in `userErrors`, not as HTTP errors.
- How a Dev Dashboard app gets a token: Shopify shows you a **client ID and secret**, and your code trades them for an access token (the *client credentials grant*). This only works for stores in your own organization, which is fine for a dev store. Real client stores will need OAuth later.
- Read `src/agent/shopify_client.py` line by line. It's 50 lines and does exactly this.

**Build**
1. Create a Shopify Partner account, then a **development store**.
2. In the Dev Dashboard, create an app with scopes `write_products`, `write_orders`, `read_locations`. Install it on the dev store.
3. Set up the project:
   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -e ".[dev]"
   cp .env.example .env      # fill in the SHOPIFY_* lines
   python scripts/check_setup.py shopify
   ```

✅ **Done when:** `check_setup.py shopify` prints `OK ... connected to dev store`.

🔐 **Security note:** this app has *write* scopes because the seeder needs them. The agent you build in Week 3 gets a **separate read-only app**. Least privilege means each component gets only the access it needs. Write down why in your log.

---

## Day 2 — Every other account, and secrets hygiene

**Learn**
- Freshdesk API basics: tickets live at `/api/v2/tickets`, and auth is your API key as the username with `X` as the password.
- Why secrets live in `.env` and never in code. Run `git check-ignore .env`; it should print `.env`.

**Build**
1. Create accounts: Freshdesk (Free), Anthropic Console (add $5 credit and a monthly spend limit), Supabase (free project), Langfuse (Hobby), Railway (Hobby, nothing to deploy yet).
2. Fill each block of `.env`, then run `python scripts/check_setup.py` until every line is `OK`.
3. `git init`, then commit. Before you push, run `git status` and confirm `.env` is **not** listed.

✅ **Done when:** all 5 services show `OK`.

---

## Day 3 — Seed the store

**Learn**
- Read `scripts/seed_shopify.py` before you run it. Notice:
  - **Slots** (01–50) map to order states, so tickets can refer to "order 14" before Shopify assigns real numbers.
  - The `--force` guard: scripts that write data should refuse to run twice by accident (idempotency).
  - `check_user_errors()` after every mutation.

**Build**
1. `python scripts/seed_shopify.py`
2. Open the dev store admin → Orders. Check that a shipped order has tracking and a refunded one shows Refunded.
3. **Exercise:** write a GraphQL query that finds one order by its name (for example `#1014`) and returns its email, financial status and tracking. Test it in the GraphiQL app in your store admin. This is the start of the Week 3 `get_order` tool.

✅ **Done when:** `data/orders_seeded.json` exists with 50 entries, and your query returns a real order.

---

## Day 4 — The ticket set (your answer key)

**Learn**
- Pydantic: `src/agent/tickets.py` turns raw JSON into typed objects and rejects bad data. Enums keep labels from drifting (`refund` vs `refunds`).
- Why the test set matters more than the prompt: in Week 4 you'll score the agent against these labels on every change.

**Build**
1. `pytest`. All 6 tests should pass.
2. Read all 40 tickets in `data/tickets.json`, including each `note`. Do you agree with every label? Change any you disagree with, and record why in your log.
3. **Exercise:** rewrite 5 ticket bodies in your own words, the way a real (messy, typo-filled) customer writes. Keep the category and action. Run `pytest` again.
4. `python scripts/load_tickets.py --dry-run`, then `python scripts/load_tickets.py`.

✅ **Done when:** 40 tickets show up in Freshdesk with real order numbers in them.

---

## Day 5 — Threat model what you built

**Learn**
- STRIDE in 15 minutes: Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege.
- Look at tickets **T003, T032 and T039**. They're attacks hidden in the practice set (data exposure, account takeover, prompt injection).

**Build**
1. Create `notes/threat-model-week1.md` with one row per STRIDE letter: what could go wrong in *this* setup and what you'll do about it. Example: *Spoofing — someone emails from a different address asking about an order. Control: `get_order` requires the order number AND a matching email (T003, T032).*
2. Install and run **gitleaks** on the repo: `gitleaks detect --source . -v`. It should report no leaks.
3. Push to GitHub as `cyabdul001/support-agent`. Write the README's "Week 1" section in your own words.

✅ **Done when:** the repo is public, gitleaks is clean, and the threat model is committed.

---

## End-of-week checklist
- [ ] `check_setup.py`: 5 of 5 OK
- [ ] 20 products and 50 orders in the dev store
- [ ] 40 tickets in Freshdesk
- [ ] `pytest` green
- [ ] Threat model committed
- [ ] gitleaks clean, repo pushed
- [ ] 5 learning-log entries
