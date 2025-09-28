from __future__ import annotations

from datetime import datetime, timezone

import pytest

from examples.tools import fake_calendar, fake_crm, fake_email, fake_fetch


def test_fake_crm_fetch_account_plans() -> None:
    acme = fake_crm.fetch_account("ceo@acme.com")
    assert acme.plan == "pro"

    example = fake_crm.fetch_account("ops@example.com")
    assert example.plan == "free"

    other = fake_crm.fetch_account("user@unknown.tld")
    assert other.plan == "free"


def test_fake_crm_lookup_success_plan_summary() -> None:
    text = fake_crm.lookup_success_plan("ceo@acme.com")
    assert "acme.com" in text and "pro" in text


def test_fake_email_send_email_is_deterministic() -> None:
    payload = dict(recipient="admin@acme.com", subject="Hello", body="Hi there")
    r1 = fake_email.send_email(**payload)
    r2 = fake_email.send_email(**payload)
    assert r1 == r2
    assert r1.status == "delivered"
    # timestamp anchored within 2024 based on content hash
    assert 1_706_985_600 <= int(r1.delivered_at) <= 1_706_985_600 + 86_400


def test_fake_calendar_schedule_meeting_deterministic_id() -> None:
    # anchor base time; function derives deterministic timestamp
    _ = datetime(2024, 3, 1, 15, 0, tzinfo=timezone.utc)
    event1 = fake_calendar.schedule_meeting(
        topic="Onboarding",
        participants=("alex@lumen.test", "jamie@acme.com"),
        hour_offset=1,
    )
    event2 = fake_calendar.schedule_meeting(
        topic="Onboarding",
        participants=("jamie@acme.com", "alex@lumen.test"),  # order-insensitive
        hour_offset=1,
    )
    assert event1.event_id == event2.event_id
    assert event1.participants == tuple(sorted(event1.participants))


def test_fake_fetch_text_responses() -> None:
    assert fake_fetch.fetch_text("https://acme.com/pricing").startswith("Free, Pro")
    with pytest.raises(ValueError):
        fake_fetch.fetch_text("https://not-known.local/")


