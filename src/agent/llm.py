"""Talk to the brain (Ollama running on this machine).

Ollama listens on http://localhost:11434. We send the conversation plus a JSON
schema, and Ollama forces the model's answer into that shape (structured output).
"""
import requests

from agent.config import env


def chat(messages: list[dict], schema: dict) -> str:
    """Send messages to the model and return its raw text answer."""
    host = env("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
    resp = requests.post(
        f"{host}/api/chat",
        json={
            "model": env("OLLAMA_MODEL", "llama3.1:8b"),
            "messages": messages,
            "format": schema,           # the answer must match this JSON schema
            "stream": False,            # one complete answer, not word by word
            "options": {"temperature": 0},  # same ticket -> same answer (repeatable tests)
        },
        timeout=300,
    )
    resp.raise_for_status()
    return resp.json()["message"]["content"]
