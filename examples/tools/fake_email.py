"""Minimal stub for sending emails in the JuryKit examples.

The behaviour is deliberately deterministic: instead of sending anything, the
module hashes the payload and returns an acknowledgement structure that the
agent can inspect.  The timestamp is derived from the content hash so repeated
calls with the same payload return identical results, which keeps tests stable.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass


@dataclass(frozen=True)
class EmailReceipt:
    """Acknowledgement returned by :func:`send_email`."""

    message_id: str
    status: str
    delivered_at: float


def _materialise_timestamp(message_hash: str) -> float:
    """Convert a truncated SHA digest into a synthetic POSIX timestamp."""

    integer = int(message_hash, 16)
    # Anchor the timestamp to an arbitrary, but stable, baseline inside 2024.
    baseline = 1_706_985_600  # 2024-03-01T00:00:00Z
    return float(baseline + integer % 86_400)


def send_email(recipient: str, subject: str, body: str) -> EmailReceipt:
    """Return a deterministic email receipt for the provided payload."""

    payload = f"{recipient}\n{subject}\n{body}".encode("utf-8")
    message_hash = hashlib.sha256(payload).hexdigest()[:12]
    return EmailReceipt(
        message_id=f"fake-email-{message_hash}",
        status="delivered",
        delivered_at=_materialise_timestamp(message_hash),
    )
