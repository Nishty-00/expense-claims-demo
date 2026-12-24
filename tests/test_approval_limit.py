"""Tests for the manager approval limit and finance-director approval."""

from __future__ import annotations

from decimal import Decimal

import pytest

from expenses.claims import (
    approve_as_finance_director,
    approve_claim,
    create_claim,
    submit_claim,
)
from expenses.clock import FixedClock
from expenses.errors import ApprovalError
from expenses.models import Category, Claim, ClaimStatus
from expenses.store import Store


def _submitted_amount(store: Store, org, clock: FixedClock, amount: str):
    claim = create_claim(
        store,
        org["employee"].id,
        Category.TRAVEL,
        f"Trip {amount}",
        amount,
        clock,
    )
    return submit_claim(store, claim.id, clock)


def test_director_fields_default_to_none() -> None:
    claim = Claim(
        id=1,
        employee_id=1,
        category=Category.OTHER,
        description="Legacy",
        amount=Decimal("10.00"),
        status=ClaimStatus.DRAFT,
    )
    assert claim.director_approved_by is None
    assert claim.director_approved_at is None


def test_manager_may_approve_claim_at_limit(
    store: Store, org, clock: FixedClock
) -> None:
    claim = _submitted_amount(store, org, clock, "1000.00")
    approved = approve_claim(store, claim.id, org["manager"].id, clock)
    assert approved.status is ClaimStatus.APPROVED
    assert approved.approved_by == org["manager"].id


def test_manager_cannot_approve_claim_above_limit(
    store: Store, org, clock: FixedClock
) -> None:
    claim = _submitted_amount(store, org, clock, "1000.01")
    with pytest.raises(ApprovalError, match="1000.00 USD"):
        approve_claim(store, claim.id, org["manager"].id, clock)
    stored = store.get_claim(claim.id)
    assert stored.status is ClaimStatus.SUBMITTED
    assert stored.approved_by is None
    assert stored.approved_at is None


def test_finance_director_can_approve_claim_above_limit(
    store: Store, org, clock: FixedClock
) -> None:
    claim = _submitted_amount(store, org, clock, "1500.00")
    clock.advance(hours=3)
    approved = approve_as_finance_director(
        store, claim.id, org["director"].id, clock
    )
    assert approved.status is ClaimStatus.APPROVED
    assert approved.director_approved_by == org["director"].id
    assert approved.director_approved_at == clock.now()


def test_non_director_cannot_use_director_approval(
    store: Store, org, clock: FixedClock
) -> None:
    claim = _submitted_amount(store, org, clock, "1500.00")
    with pytest.raises(ApprovalError, match="finance director"):
        approve_as_finance_director(store, claim.id, org["manager"].id, clock)
    assert store.get_claim(claim.id).status is ClaimStatus.SUBMITTED
