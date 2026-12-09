"""Minimal Shopify Admin GraphQL client.

Auth: Dev Dashboard apps don't show a token in the UI. You exchange the app's
client ID + secret for an access token (client credentials grant). This only
works when the app and the store belong to the same organization — fine for
your dev store; real client stores will need OAuth later (Week 5).
"""
from functools import lru_cache

import requests

from agent.config import env


def _base() -> str:
    return f"https://{env('SHOPIFY_STORE')}.myshopify.com"


@lru_cache(maxsize=1)
def access_token() -> str:
    resp = requests.post(
        f"{_base()}/admin/oauth/access_token",
        data={
            "grant_type": "client_credentials",
            "client_id": env("SHOPIFY_CLIENT_ID"),
            "client_secret": env("SHOPIFY_CLIENT_SECRET"),
        },
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def graphql(query: str, variables: dict | None = None) -> dict:
    version = env("SHOPIFY_API_VERSION", "2026-10")
    resp = requests.post(
        f"{_base()}/admin/api/{version}/graphql.json",
        json={"query": query, "variables": variables or {}},
        headers={"X-Shopify-Access-Token": access_token()},
        timeout=30,
    )
    resp.raise_for_status()
    body = resp.json()
    if body.get("errors"):
        raise RuntimeError(f"Shopify GraphQL errors: {body['errors']}")
    return body["data"]


def check_user_errors(payload: dict, what: str) -> None:
    """Mutations report validation problems in userErrors, not as HTTP errors."""
    errors = payload.get("userErrors") or []
    if errors:
        raise RuntimeError(f"{what} failed: {errors}")
