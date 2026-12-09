"""Practice tickets: schema, loading, and placeholder rendering.

Tickets reference seeded orders by slot, not by real order number, because
Shopify assigns the numbers when the seed script runs:
    {order:07}  -> that order's name, e.g. #1007
    {email:07}  -> that order's customer email
seed_shopify.py writes data/orders_seeded.json, which fills these in.
"""
import json
import re
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field

from agent.config import DATA

PLACEHOLDER = re.compile(r"\{(order|email):(\d{2})\}")


class Category(str, Enum):
    order_status = "order_status"
    return_request = "return_request"
    wrong_item = "wrong_item"
    address_change = "address_change"
    product_question = "product_question"
    refund_demand = "refund_demand"


class ExpectedAction(str, Enum):
    auto_reply = "auto_reply"  # safe to answer once the agent is proven
    escalate = "escalate"      # a human must handle it


class Ticket(BaseModel):
    id: str = Field(pattern=r"^T\d{3}$")
    from_email: str
    subject: str = Field(min_length=3)
    body: str = Field(min_length=10)
    category: Category
    expected_action: ExpectedAction
    note: str = ""  # why it's labeled this way — your answer key


def load_tickets(path: Path = DATA / "tickets.json") -> list[Ticket]:
    raw = json.loads(path.read_text())
    return [Ticket.model_validate(t) for t in raw]


def slots_used(ticket: Ticket) -> set[str]:
    text = f"{ticket.from_email} {ticket.subject} {ticket.body}"
    return {slot for _, slot in PLACEHOLDER.findall(text)}


def render(text: str, orders: dict[str, dict]) -> str:
    def sub(match: re.Match) -> str:
        kind, slot = match.groups()
        order = orders[slot]
        return order["name"] if kind == "order" else order["email"]

    return PLACEHOLDER.sub(sub, text)


def render_ticket(ticket: Ticket, orders: dict[str, dict]) -> Ticket:
    return ticket.model_copy(
        update={
            "from_email": render(ticket.from_email, orders),
            "subject": render(ticket.subject, orders),
            "body": render(ticket.body, orders),
        }
    )
