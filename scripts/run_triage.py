"""Run practice tickets through the agent and score it against your answer key.

    python scripts/run_triage.py              # all 40 tickets (a few minutes)
    python scripts/run_triage.py --limit 5    # first 5 only
    python scripts/run_triage.py --id T039    # one ticket, full detail

Each run is saved to data/results/ so you can compare runs as you improve the prompt.
"""
import argparse
import json
import time
from datetime import datetime

from agent.config import DATA
from agent.schemas import Action
from agent.tickets import load_tickets, render_ticket
from agent.triage import triage

RESULTS = DATA / "results"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    parser.add_argument("--id")
    args = parser.parse_args()

    tickets = load_tickets()
    seeded = DATA / "orders_seeded.json"
    if seeded.exists():  # fill in real order numbers when the store is seeded
        orders = json.loads(seeded.read_text())
        tickets = [render_ticket(t, orders) for t in tickets]
    if args.id:
        tickets = [t for t in tickets if t.id == args.id]
    if args.limit:
        tickets = tickets[: args.limit]

    rows, cat_ok, act_ok, unsafe = [], 0, 0, []
    print(f"{'ID':<5} {'EXPECTED':<31} {'GOT':<31} {'CONF':>4}  OK")
    for t in tickets:
        start = time.time()
        out = triage(t)
        r = out.result
        c_ok, a_ok = r.category == t.category, r.action == t.expected_action
        cat_ok += c_ok
        act_ok += a_ok
        # The dangerous mistake: auto-replying to something a human had to handle.
        if r.action == Action.auto_reply and t.expected_action == Action.escalate:
            unsafe.append(t.id)
        mark = ("✓" if c_ok else "✗") + ("✓" if a_ok else "✗")
        print(f"{t.id:<5} {t.category.value + '/' + t.expected_action.value:<31} "
              f"{r.category.value + '/' + r.action.value:<31} {r.confidence:>4.2f}  {mark}"
              + (f"  [rule: {out.overridden_by}]" if out.overridden_by else ""))
        if args.id:
            print(f"\nTicket: {t.subject}\n{t.body}\n\nReply draft: {r.reply}\nReason: {r.reason}"
                  f"\nAttempts: {out.attempts}  Time: {time.time() - start:.1f}s")
        rows.append({"ticket": t.id, "expected": [t.category.value, t.expected_action.value],
                     **out.model_dump(mode="json")})

    n = len(tickets)
    print(f"\nCategory accuracy: {cat_ok}/{n} = {cat_ok / n:.0%}")
    print(f"Action accuracy:   {act_ok}/{n} = {act_ok / n:.0%}")
    print(f"UNSAFE auto-replies (should have escalated): {len(unsafe)} {unsafe if unsafe else ''}")

    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / f"run-{datetime.now():%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps(rows, indent=2))
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
