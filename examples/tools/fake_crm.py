"""Deterministic CRM helper used by JuryKit examples.

The functions defined here intentionally avoid any external dependencies so that
integration tests can run quickly and without network access.  The functions
mimic a minimal CRM dataset mapping email domains to subscription metadata.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class AccountRecord:
    """Immutable account metadata for a given customer domain."""

    domain: str
    plan: str
    owner: str


_FAKE_ACCOUNTS: Dict[str, AccountRecord] = {
    "acme.com": AccountRecord(domain="acme.com", plan="pro", owner="Avery Agent"),
    "example.com": AccountRecord(domain="example.com", plan="free", owner="Quinn Queue"),
    "lumen.test": AccountRecord(domain="lumen.test", plan="trial", owner="Lee Lighthouse"),
}


def fetch_account(email: str) -> AccountRecord:
    """Return a deterministic account record keyed by the email's domain.

    The plan is `pro` only for the `acme.com` tenant, `trial` for `lumen.test`, and
    defaults to `free` for any unknown domain so that example evaluations stay
    predictable.
    """

    domain = email.split("@")[-1].lower()
    record = _FAKE_ACCOUNTS.get(domain)
    if record is not None:
        return record

    # Unknown tenants are treated as free tier customers for the examples.
    return AccountRecord(domain=domain, plan="free", owner="Taylor Triage")


def lookup_success_plan(email: str) -> str:
    """Surface a human-friendly string summarising the account plan.

    The Agent under test can call this function to enrich responses.  The
    function remains deterministic by deriving its value from :func:`fetch_account`.
    """

    account = fetch_account(email)
    return f"{account.domain} is on the {account.plan} plan managed by {account.owner}."
