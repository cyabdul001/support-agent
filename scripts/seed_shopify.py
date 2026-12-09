"""Fill your Shopify DEVELOPMENT store with 20 products and 50 test orders.

Slots 01-50 map to order states (the tickets in data/tickets.json rely on this):
    01-12  paid, not shipped
    13-30  shipped, in transit
    31-44  delivered
    45-50  refunded

Writes data/orders_seeded.json so tickets can reference orders by slot.

Run:  python scripts/seed_shopify.py

Safe to run again: it skips products and orders that already exist (found by
their "seed" tags) and only creates what's missing. Dev stores limit how fast
orders can be created, so it paces itself and waits when Shopify says
"Too many attempts".

App scopes needed: write_products, write_orders, read_locations.
Only ever point this at a development store.
"""
import argparse
import json
import random
import sys
import time

from agent.config import DATA
from agent.shopify_client import check_user_errors, graphql

OUT = DATA / "orders_seeded.json"

PRODUCTS = [
    ("Canvas Weekender Bag", "Bags", "89.00"),
    ("Merino Crew Sweater", "Apparel", "120.00"),
    ("Ceramic Pour-Over Set", "Kitchen", "54.00"),
    ("Insulated Steel Bottle", "Kitchen", "32.00"),
    ("Leather Card Wallet", "Accessories", "45.00"),
    ("Organic Cotton Tee", "Apparel", "28.00"),
    ("Wool Beanie", "Apparel", "26.00"),
    ("Trail Running Socks (3-pack)", "Apparel", "22.00"),
    ("Linen Throw Blanket", "Home", "98.00"),
    ("Soy Candle - Cedar", "Home", "24.00"),
    ("Bamboo Cutting Board", "Kitchen", "38.00"),
    ("Phone Case - Matte Black", "Accessories", "30.00"),
    ("Canvas Tote", "Bags", "34.00"),
    ("Denim Chore Jacket", "Apparel", "148.00"),
    ("Hand-Thrown Mug", "Kitchen", "29.00"),
    ("Desk Lamp - Brass", "Home", "110.00"),
    ("Rain Shell Jacket", "Apparel", "165.00"),
    ("Travel Toiletry Kit", "Bags", "42.00"),
    ("Cast Iron Skillet 10in", "Kitchen", "58.00"),
    ("Recycled Wool Scarf", "Accessories", "48.00"),
]

CITIES = [
    ("Los Angeles", "CA", "90012"), ("Austin", "TX", "78701"), ("Denver", "CO", "80202"),
    ("Seattle", "WA", "98101"), ("Chicago", "IL", "60601"), ("Atlanta", "GA", "30303"),
]

PRODUCT_CREATE = """
mutation($product: ProductCreateInput!) {
  productCreate(product: $product) { product { id title } userErrors { field message } }
}"""

LOCATION = "query { locations(first: 1) { nodes { id name } } }"

ORDER_CREATE = """
mutation($order: OrderCreateOrderInput!, $options: OrderCreateOptionsInput) {
  orderCreate(order: $order, options: $options) {
    order { id name email displayFinancialStatus displayFulfillmentStatus }
    userErrors { field message }
  }
}"""


def state_for(slot: int) -> str:
    if slot <= 12:
        return "paid_unfulfilled"
    if slot <= 30:
        return "shipped"
    if slot <= 44:
        return "delivered"
    return "refunded"


def build_order(slot: int, location_id: str, rng: random.Random) -> dict:
    title, _, price = rng.choice(PRODUCTS)
    city, province, zipcode = rng.choice(CITIES)
    state = state_for(slot)
    order = {
        "email": f"customer{slot:02}@example.com",
        "lineItems": [{
            "title": title,
            "quantity": rng.choice([1, 1, 2]),
            "priceSet": {"shopMoney": {"amount": price, "currencyCode": "USD"}},
        }],
        "financialStatus": "REFUNDED" if state == "refunded" else "PAID",
        "shippingAddress": {
            "firstName": "Test", "lastName": f"Customer{slot:02}",
            "address1": f"{100 + slot} Main St", "city": city,
            "provinceCode": province, "countryCode": "US", "zip": zipcode,
        },
        "tags": ["seed", f"seed-{slot:02}", state],
    }
    if state in ("shipped", "delivered"):
        order["fulfillment"] = {
            "locationId": location_id,
            "trackingCompany": "UPS",
            "trackingNumber": f"1Z999AA1{slot:010d}",
            "shipmentStatus": "IN_TRANSIT" if state == "shipped" else "DELIVERED",
            "notifyCustomer": False,
        }
    return order


SEEDED_PRODUCTS = 'query { products(first: 1, query: "tag:seed") { nodes { id } } }'

SEEDED_ORDERS = """
query { orders(first: 100, query: "tag:seed") { nodes { id name email tags } } }"""

PACE_SECONDS = 13       # dev stores only accept a few new orders per minute
THROTTLE_WAIT = 60      # how long to back off when Shopify says "Too many attempts"
MAX_RETRIES = 10


def find_seeded_orders() -> dict[str, dict]:
    """Orders from earlier runs, keyed by slot, found by their seed-NN tag."""
    found: dict[str, dict] = {}
    for o in graphql(SEEDED_ORDERS)["orders"]["nodes"]:
        for tag in o["tags"]:
            if tag.startswith("seed-") and tag[5:].isdigit():
                slot = f"{int(tag[5:]):02}"
                found.setdefault(slot, {"name": o["name"], "email": o["email"], "id": o["id"],
                                        "state": state_for(int(slot))})
    return found


def create_order(slot: int, location_id: str, rng: random.Random) -> dict:
    """Create one order, backing off and retrying when Shopify throttles us."""
    order = build_order(slot, location_id, rng)
    for attempt in range(1, MAX_RETRIES + 1):
        data = graphql(ORDER_CREATE, {
            "order": order,
            "options": {"sendReceipt": False, "sendFulfillmentReceipt": False},
        })["orderCreate"]
        errors = data.get("userErrors") or []
        if any("Too many attempts" in e["message"] for e in errors):
            print(f"  {slot:02} throttled by Shopify, waiting {THROTTLE_WAIT}s (try {attempt}/{MAX_RETRIES})...")
            time.sleep(THROTTLE_WAIT)
            continue
        check_user_errors(data, f"orderCreate slot {slot:02}")
        return data["order"]
    sys.exit(f"Still throttled after {MAX_RETRIES} tries. Wait 10 minutes and run again; it resumes.")


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    rng = random.Random(42)  # same "random" picks every run

    if graphql(SEEDED_PRODUCTS)["products"]["nodes"]:
        print("Products already seeded, skipping.")
    else:
        print("Creating 20 products...")
        for title, ptype, _ in PRODUCTS:
            data = graphql(PRODUCT_CREATE, {"product": {
                "title": title, "productType": ptype, "vendor": "Evolution Demo Co", "tags": ["seed"],
            }})["productCreate"]
            check_user_errors(data, f"productCreate {title}")
            print(f"  + {title}")
            time.sleep(0.3)

    locations = graphql(LOCATION)["locations"]["nodes"]
    if not locations:
        sys.exit("No location found. Add one in Settings > Locations.")
    location_id = locations[0]["id"]

    seeded = find_seeded_orders()
    todo = [s for s in range(1, 51) if f"{s:02}" not in seeded]
    print(f"Orders: {len(seeded)} already exist, {len(todo)} to create "
          f"(about {len(todo) * PACE_SECONDS // 60 + 1} min, Shopify limits dev stores)...")

    for slot in todo:
        o = create_order(slot, location_id, rng)
        seeded[f"{slot:02}"] = {"name": o["name"], "email": o["email"], "id": o["id"], "state": state_for(slot)}
        OUT.write_text(json.dumps(dict(sorted(seeded.items())), indent=2))  # save progress each time
        print(f"  {slot:02} {o['name']:>7} {state_for(slot):<17} {o['displayFinancialStatus']}/{o['displayFulfillmentStatus']}")
        time.sleep(PACE_SECONDS)

    OUT.write_text(json.dumps(dict(sorted(seeded.items())), indent=2))
    print(f"\nDone. {len(seeded)} orders recorded in {OUT}")


if __name__ == "__main__":
    main()
