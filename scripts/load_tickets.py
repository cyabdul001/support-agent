"""Create the 40 practice tickets in Freshdesk, with real order numbers filled in.

    python scripts/load_tickets.py --dry-run   # print what would be sent
    python scripts/load_tickets.py             # create them

Needs data/orders_seeded.json (run seed_shopify.py first).
Labels (category, expected_action) are NOT sent — Freshdesk sees only what a
real customer would send. The labels stay here as your answer key.
"""
import argparse
import json
import sys
import time

import requests

from agent.config import DATA, env
from agent.tickets import load_tickets, render_ticket

SEEDED = DATA / "orders_seeded.json"
OUT = DATA / "freshdesk_ids.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not SEEDED.exists():
        sys.exit("Run scripts/seed_shopify.py first.")
    if OUT.exists() and not args.dry_run:
        sys.exit(f"{OUT.name} exists — tickets already loaded. Delete it to load again.")

    orders = json.loads(SEEDED.read_text())
    tickets = [render_ticket(t, orders) for t in load_tickets()]

    created = {}
    for t in tickets:
        if args.dry_run:
            print(f"{t.id} | {t.from_email:<28} | {t.subject}")
            continue
        r = requests.post(
            f"https://{env('FRESHDESK_DOMAIN')}.freshdesk.com/api/v2/tickets",
            auth=(env("FRESHDESK_API_KEY"), "X"),
            json={"email": t.from_email, "subject": t.subject, "description": t.body,
                  "status": 2, "priority": 1},
            timeout=15,
        )
        if r.status_code == 429:  # rate limited: wait as told, then retry once
            time.sleep(int(r.headers.get("Retry-After", "30")))
            r = requests.post(r.request.url, data=r.request.body, headers=r.request.headers, timeout=15)
        r.raise_for_status()
        created[t.id] = r.json()["id"]
        print(f"{t.id} -> Freshdesk #{created[t.id]}")
        time.sleep(1)

    if not args.dry_run:
        OUT.write_text(json.dumps(created, indent=2))
        print(f"\nCreated {len(created)} tickets. Wrote {OUT}")


if __name__ == "__main__":
    main()
