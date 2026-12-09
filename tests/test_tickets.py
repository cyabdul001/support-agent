"""The practice set is your answer key. These tests keep it honest as you edit it."""
from collections import Counter

from agent.tickets import Category, ExpectedAction, load_tickets, render, slots_used

TICKETS = load_tickets()


def test_forty_tickets_with_unique_ids():
    assert len(TICKETS) == 40
    assert len({t.id for t in TICKETS}) == 40


def test_category_mix_matches_plan():
    counts = Counter(t.category for t in TICKETS)
    assert counts == {
        Category.order_status: 15,
        Category.return_request: 8,
        Category.wrong_item: 5,
        Category.address_change: 4,
        Category.product_question: 4,
        Category.refund_demand: 4,
    }


def test_money_and_fulfillment_errors_always_escalate():
    for t in TICKETS:
        if t.category in (Category.refund_demand, Category.wrong_item):
            assert t.expected_action == ExpectedAction.escalate, t.id


def test_slots_exist_in_seed_range():
    for t in TICKETS:
        for slot in slots_used(t):
            assert 1 <= int(slot) <= 50, t.id


def test_every_ticket_has_an_answer_key_note():
    assert all(t.note for t in TICKETS)


def test_render_fills_placeholders():
    orders = {"07": {"name": "#1007", "email": "customer07@example.com"}}
    assert render("Order {order:07} from {email:07}", orders) == "Order #1007 from customer07@example.com"
