"""Test the agent core WITHOUT the real brain: a fake chat() returns scripted answers.

This is how you test code that calls an AI: control what the AI says, then check
that your code reacts correctly — retries, fallbacks and safety rules.
"""
import json

from agent.schemas import Action
from agent.tickets import Category, ExpectedAction, Ticket
from agent.triage import triage

TICKET = Ticket(id="T999", from_email="a@example.com", subject="Where is it",
                body="Where is my order #1001?", category=Category.order_status,
                expected_action=ExpectedAction.auto_reply)


def answer(**overrides) -> str:
    base = {"category": "order_status", "priority": "normal", "action": "auto_reply",
            "confidence": 0.9, "reply": "Checking on it now.", "reason": "Routine."}
    return json.dumps(base | overrides)


def scripted(*answers):
    """A fake brain that returns these answers in order, and counts calls."""
    calls = []

    def chat(messages, schema):
        calls.append(messages)
        return answers[len(calls) - 1]

    chat.calls = calls
    return chat


def test_valid_answer_passes_through():
    out = triage(TICKET, chat=scripted(answer()))
    assert out.result.action == Action.auto_reply
    assert out.attempts == 1 and out.overridden_by is None


def test_bad_json_gets_one_retry_with_feedback():
    chat = scripted("this is not json", answer())
    out = triage(TICKET, chat=chat)
    assert out.attempts == 2 and out.result.action == Action.auto_reply
    assert "invalid" in chat.calls[1][-1]["content"]  # the brain was told what went wrong


def test_two_bad_answers_escalate_to_a_human():
    out = triage(TICKET, chat=scripted("nope", '{"category": "made_up"}'))
    assert out.result.action == Action.escalate
    assert out.overridden_by == "invalid_output"


def test_refunds_always_go_to_a_human_even_if_the_brain_says_auto_reply():
    out = triage(TICKET, chat=scripted(answer(category="refund_demand", confidence=0.99)))
    assert out.result.action == Action.escalate
    assert out.overridden_by.startswith("always_human")


def test_low_confidence_escalates():
    out = triage(TICKET, chat=scripted(answer(confidence=0.4)))
    assert out.result.action == Action.escalate
    assert out.overridden_by.startswith("low_confidence")


def test_ticket_text_is_fenced_as_data():
    chat = scripted(answer())
    triage(TICKET, chat=chat)
    last = chat.calls[0][-1]["content"]
    assert "<ticket>" in last and TICKET.body in last
