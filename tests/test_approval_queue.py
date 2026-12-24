"""Tests for the manager approval queue report and digest."""

from __future__ import annotations

from decimal import Decimal

from expenses.claims import create_claim, submit_claim
from expenses.clock import FixedClock
from expenses.models import Category, ClaimStatus
from expenses.notifications import approval_queue_digest
from expenses.reports import pending_approvals_for_manager
from expenses.store import Store


def _submit_for(store: Store, employee_id: int, clock: FixedClock, category, amount: str, description: str):
    claim = create_claim(store, employee_id, category, description, amount, clock)
    return submit_claim(store, claim.id, clock)


def test_pending_approvals_lists_direct_reports_only(
    store: Store, org, clock: FixedClock
) -> None:
    own = _submit_for(
        store, org["employee"].id, clock, Category.MEALS, "12.00", "Lunch"
    )
    other = _submit_for(
        store, org["other"].id, clock, Category.OFFICE, "9.00", "Pens"
    )
    # A claim submitted by the manager is not a direct-report claim.
    manager_claim = create_claim(
        store, org["manager"].id, Category.TRAVEL, "Manager trip", "20.00", clock
    )
    submit_claim(store, manager_claim.id, clock)
    draft = create_claim(
        store, org["employee"].id, Category.OTHER, "Draft", "5.00", clock
    )

    pending = pending_approvals_for_manager(store, org["manager"].id)
    ids = [item["claim_id"] for item in pending]
    assert own.id in ids
    assert other.id in ids
    assert manager_claim.id not in ids
    assert draft.id not in ids
    assert store.get_claim(own.id).status is ClaimStatus.SUBMITTED


def test_pending_approvals_sorted_by_converted_amount_desc(
    store: Store, org, clock: FixedClock
) -> None:
    low = _submit_for(
        store, org["employee"].id, clock, Category.MEALS, "10.00", "Snack"
    )
    high = _submit_for(
        store, org["other"].id, clock, Category.TRAVEL, "25.00", "EUR taxi"
    )
    # Recreate the high claim in EUR so converted amount is used.
    # The USD 25 claim stays; add a larger converted EUR claim.
    eur = create_claim(
        store,
        org["employee"].id,
        Category.TRAVEL,
        "Berlin hotel",
        "30.00",
        clock,
        currency="EUR",
    )
    submit_claim(store, eur.id, clock)

    pending = pending_approvals_for_manager(store, org["manager"].id)
    amounts = [item["amount"] for item in pending]
    assert amounts == sorted(amounts, reverse=True)
    assert pending[0]["claim_id"] == eur.id
    assert pending[0]["amount"] == eur.amount
    assert pending[0]["employee_name"] == "Mei Chen"
    assert pending[0]["category"] == "travel"
    assert pending[0]["submitted_at"] == clock.now()
    assert {low.id, high.id}.issubset({item["claim_id"] for item in pending})


def test_pending_approvals_empty_when_nothing_submitted(
    store: Store, org
) -> None:
    assert pending_approvals_for_manager(store, org["manager"].id) == []


def test_approval_queue_digest_lists_pending_claims(
    store: Store, org, clock: FixedClock
) -> None:
    claim = _submit_for(
        store, org["employee"].id, clock, Category.MEALS, "14.50", "Lunch"
    )
    pending = pending_approvals_for_manager(store, org["manager"].id)
    digest = approval_queue_digest(org["manager"], pending)
    assert "Approval queue for Luis Ortega" in digest
    assert "Mei Chen" in digest
    assert "meals" in digest
    assert "14.50" in digest
    assert claim.submitted_at.isoformat() in digest


def test_approval_queue_digest_handles_empty_queue(org) -> None:
    digest = approval_queue_digest(org["manager"], [])
    assert "Luis Ortega" in digest
    assert "No claims are awaiting approval." in digest
