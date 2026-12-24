"""Tests for receipt references required above the 50 USD threshold."""

from __future__ import annotations

from decimal import Decimal

import pytest

from expenses.claims import create_claim, submit_claim
from expenses.clock import FixedClock
from expenses.errors import InvalidClaimError
from expenses.models import Category, Claim, ClaimStatus
from expenses.store import Store


def test_receipt_ref_defaults_to_none_on_claim() -> None:
    claim = Claim(
        id=1,
        employee_id=1,
        category=Category.MEALS,
        description="Snack",
        amount=Decimal("4.00"),
        status=ClaimStatus.DRAFT,
    )
    assert claim.receipt_ref is None


def test_submit_over_threshold_without_receipt_raises(
    store: Store, org, clock: FixedClock
) -> None:
    claim = create_claim(
        store,
        org["employee"].id,
        Category.TRAVEL,
        "Hotel night",
        Decimal("50.01"),
        clock,
    )
    with pytest.raises(InvalidClaimError, match="receipt reference is required"):
        submit_claim(store, claim.id, clock)
    stored = store.get_claim(claim.id)
    assert stored.status is ClaimStatus.DRAFT
    assert stored.receipt_ref is None


def test_submit_over_threshold_with_receipt_stores_ref(
    store: Store, org, clock: FixedClock
) -> None:
    claim = create_claim(
        store,
        org["employee"].id,
        Category.TRAVEL,
        "Hotel night",
        Decimal("80.00"),
        clock,
    )
    submitted = submit_claim(store, claim.id, clock, receipt_ref="RCPT-100")
    assert submitted.status is ClaimStatus.SUBMITTED
    assert submitted.receipt_ref == "RCPT-100"


def test_submit_at_or_below_threshold_does_not_require_receipt(
    store: Store, org, clock: FixedClock
) -> None:
    at_limit = create_claim(
        store,
        org["employee"].id,
        Category.OFFICE,
        "Keyboard",
        Decimal("50.00"),
        clock,
    )
    below = create_claim(
        store,
        org["employee"].id,
        Category.MEALS,
        "Lunch",
        Decimal("18.00"),
        clock,
    )
    submitted_limit = submit_claim(store, at_limit.id, clock)
    submitted_below = submit_claim(store, below.id, clock)
    assert submitted_limit.status is ClaimStatus.SUBMITTED
    assert submitted_below.status is ClaimStatus.SUBMITTED
    assert submitted_limit.receipt_ref is None
    assert submitted_below.receipt_ref is None


def test_submit_uses_converted_usd_amount_for_threshold(
    store: Store, org, clock: FixedClock
) -> None:
    # 47 EUR * 1.08 = 50.76 USD, which is above the threshold.
    claim = create_claim(
        store,
        org["employee"].id,
        Category.TRAVEL,
        "Museum tickets",
        Decimal("47.00"),
        clock,
        currency="EUR",
    )
    assert claim.amount > Decimal("50.00")
    with pytest.raises(InvalidClaimError, match="50.00 USD"):
        submit_claim(store, claim.id, clock)
    submitted = submit_claim(store, claim.id, clock, receipt_ref="EU-47")
    assert submitted.receipt_ref == "EU-47"


def test_submit_stores_optional_receipt_below_threshold(
    store: Store, org, clock: FixedClock
) -> None:
    claim = create_claim(
        store,
        org["employee"].id,
        Category.MEALS,
        "Coffee",
        Decimal("6.00"),
        clock,
    )
    submitted = submit_claim(store, claim.id, clock, receipt_ref="  CAFE-1  ")
    assert submitted.receipt_ref == "CAFE-1"


def test_existing_submit_validation_still_runs_before_receipt_check(
    store: Store, org, clock: FixedClock
) -> None:
    claim = create_claim(
        store,
        org["employee"].id,
        Category.OTHER,
        "   ",
        Decimal("90.00"),
        clock,
    )
    with pytest.raises(InvalidClaimError, match="description must not be empty"):
        submit_claim(store, claim.id, clock)
