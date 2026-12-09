"""Check that every service in .env is reachable. Run it after each account you set up.

    python scripts/check_setup.py            # all services
    python scripts/check_setup.py shopify    # just one: shopify, freshdesk, anthropic, supabase, langfuse
"""
import sys

import requests

from agent.config import env, missing

SERVICES = {
    "shopify": ["SHOPIFY_STORE", "SHOPIFY_CLIENT_ID", "SHOPIFY_CLIENT_SECRET"],
    "freshdesk": ["FRESHDESK_DOMAIN", "FRESHDESK_API_KEY"],
    "anthropic": ["ANTHROPIC_API_KEY"],
    "supabase": ["SUPABASE_URL", "SUPABASE_KEY"],
    "langfuse": ["LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY"],
}


def check_shopify() -> str:
    from agent.shopify_client import graphql
    shop = graphql("query { shop { name plan { partnerDevelopment } } }")["shop"]
    if not shop["plan"]["partnerDevelopment"]:
        return f"WARNING: '{shop['name']}' is NOT a development store — don't seed it"
    return f"connected to dev store '{shop['name']}'"


def check_freshdesk() -> str:
    r = requests.get(
        f"https://{env('FRESHDESK_DOMAIN')}.freshdesk.com/api/v2/tickets?per_page=1",
        auth=(env("FRESHDESK_API_KEY"), "X"), timeout=15,
    )
    r.raise_for_status()
    return "API key works"


def check_anthropic() -> str:
    import anthropic
    model = env("ANTHROPIC_MODEL", "claude-haiku-5-5")
    msg = anthropic.Anthropic().messages.create(
        model=model, max_tokens=10, messages=[{"role": "user", "content": "Reply with: ok"}],
    )
    return f"{model} replied '{msg.content[0].text.strip()}'"


def check_supabase() -> str:
    r = requests.get(f"{env('SUPABASE_URL').rstrip('/')}/auth/v1/health",
                     headers={"apikey": env("SUPABASE_KEY")}, timeout=15)
    r.raise_for_status()
    return "project reachable"


def check_langfuse() -> str:
    host = env("LANGFUSE_HOST", "https://cloud.langfuse.com").rstrip("/")
    r = requests.get(f"{host}/api/public/projects",
                     auth=(env("LANGFUSE_PUBLIC_KEY"), env("LANGFUSE_SECRET_KEY")), timeout=15)
    r.raise_for_status()
    return "keys valid"


CHECKS = {
    "shopify": check_shopify, "freshdesk": check_freshdesk, "anthropic": check_anthropic,
    "supabase": check_supabase, "langfuse": check_langfuse,
}


def main() -> None:
    wanted = sys.argv[1:] or list(CHECKS)
    failures = 0
    for name in wanted:
        gaps = missing(*SERVICES[name])
        if gaps:
            print(f"[ SKIP ] {name:<10} not configured: {', '.join(gaps)}")
            failures += 1
            continue
        try:
            print(f"[  OK  ] {name:<10} {CHECKS[name]()}")
        except Exception as exc:  # show the reason, keep checking the rest
            print(f"[ FAIL ] {name:<10} {type(exc).__name__}: {exc}")
            failures += 1
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
