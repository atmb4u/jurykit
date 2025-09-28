"""Simple deterministic content fetcher for JuryKit integration tests."""
from __future__ import annotations

from typing import Dict

_FAKE_RESPONSES: Dict[str, str] = {
    "https://status.acme.com/api/v1/current": "All systems operational",
    "https://acme.com/pricing": "Free, Pro, Enterprise",
    "https://lumen.test/docs/tooling": "Tool handoff guide v3",
}


def fetch_text(url: str) -> str:
    """Return pre-baked content for known URLs; raise for missing entries."""

    if url not in _FAKE_RESPONSES:
        raise ValueError(f"unknown url for fake fetcher: {url}")
    return _FAKE_RESPONSES[url]
