"""Load settings from .env. Secrets come from the environment only — never from code."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"

load_dotenv(ROOT / ".env")


def env(name: str, default: str | None = None) -> str:
    value = os.getenv(name) or default
    if not value:
        raise RuntimeError(f"Missing {name} — set it in .env (see .env.example)")
    return value


def missing(*names: str) -> list[str]:
    """Return the names that are not set, so callers can report all gaps at once."""
    return [n for n in names if not os.getenv(n)]
