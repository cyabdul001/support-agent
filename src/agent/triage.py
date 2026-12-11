"""The agent core: ask the brain, check its answer, enforce the rules in code.

The brain suggests. The code decides. Rules that protect money and customers
live here, in Python, where a clever ticket can't talk its way past them.
"""
import json
import re
from collections.abc import Callable

import requests
from pydantic import ValidationError

from agent import llm
from agent.prompt import build_messages
from agent.schemas import Action, Priority, TriageOutcome, TriageResult
from agent.tickets import Category, Ticket

MIN_CONFIDENCE = 0.7

# Categories a machine must never close on its own.
ALWAYS_HUMAN = {Category.refund_demand, Category.wrong_item}

# Words that mean "the customer wants the store to DO something, or wants an
# exception, or asks what only the store knows". The small model misses these,
# so code catches them. Over-matching is fine: it only costs a human a look.
ACTION_REQUEST = re.compile(
    r"\b(cancel|combine|merge|ship (?:them )?together|label|redirect|reroute|"
    r"intercept|change (?:the|my) order|restock|back in stock|"
    r"wrong (?:city|place|address)|after \d+ (?:days|weeks|months)|months? ago)\b",
    re.IGNORECASE,
)

SAFE_FALLBACK_REPLY = (
    "Thanks for your message. I've passed it to our team, and a person will get back to you shortly."
)

ChatFn = Callable[[list[dict], dict], str]


def triage(ticket: Ticket, chat: ChatFn = llm.chat) -> TriageOutcome:
    messages = build_messages(ticket.subject, ticket.body, ticket.from_email)
    schema = inline_refs(TriageResult.model_json_schema())

    result, attempts = None, 0
    for attempts in (1, 2):  # one try, plus one retry
        try:
            raw = chat(messages, schema)
        except requests.RequestException as err:
            # The brain is down, slow, or unreachable: a human takes it, no crash.
            return fallback(ticket.id, attempts, "brain_unavailable", f"Model call failed: {short(err)}")
        try:
            result = TriageResult.model_validate(json.loads(raw))
            break
        except (json.JSONDecodeError, ValidationError) as err:
            # Tell the brain exactly what was wrong, then let it try once more.
            messages = messages + [
                {"role": "assistant", "content": raw},
                {"role": "user", "content": f"That answer was invalid: {short(err)}. "
                                            "Reply again with ONLY the corrected JSON form."},
            ]

    if result is None:  # two bad answers -> a human takes over
        return fallback(ticket.id, attempts, "invalid_output", "Model output failed validation twice.")

    return enforce_rules(ticket, result, attempts)


def enforce_rules(ticket: Ticket, result: TriageResult, attempts: int) -> TriageOutcome:
    """Code-level guardrails. These win over whatever the brain said."""
    rule = None
    if result.action == Action.auto_reply:
        text = f"{ticket.subject} {ticket.body}"
        if result.category in ALWAYS_HUMAN:
            rule = f"always_human:{result.category.value}"
        elif match := ACTION_REQUEST.search(text):
            rule = f"action_request:{match.group(0).lower()}"
        elif result.confidence < MIN_CONFIDENCE:
            rule = f"low_confidence:{result.confidence:.2f}"
    if rule:
        result = result.model_copy(update={"action": Action.escalate})
    return TriageOutcome(ticket_id=ticket.id, result=result, attempts=attempts, overridden_by=rule)


def fallback(ticket_id: str, attempts: int, rule: str, reason: str) -> TriageOutcome:
    return TriageOutcome(
        ticket_id=ticket_id, attempts=attempts, overridden_by=rule,
        result=TriageResult(
            category=Category.order_status, priority=Priority.normal,
            action=Action.escalate, confidence=0.0,
            reply=SAFE_FALLBACK_REPLY, reason=reason,
        ),
    )


def inline_refs(schema: dict) -> dict:
    """Replace {"$ref": "#/$defs/X"} with X itself. Local models follow flat schemas better."""
    defs = schema.pop("$defs", {})

    def walk(node):
        if isinstance(node, dict):
            if "$ref" in node:
                return walk(defs[node["$ref"].split("/")[-1]])
            return {k: walk(v) for k, v in node.items()}
        if isinstance(node, list):
            return [walk(v) for v in node]
        return node

    return walk(schema)


def short(err: Exception) -> str:
    return str(err).replace("\n", " ")[:300]
