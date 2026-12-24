"""Tests for meals and travel spending limits at submission."""

from __future__ import annotations

from decimal import Decimal

import pytest

from expenses.claims import create_claim, submit_claim
from expenses.clock import FixedClock
from expenses.errors import InvalidClaimError
from expenses.models import Category, ClaimStatus
from expenses.store import Store


def test_meals_over_limit_are_rejected(store: Store, org, clock: FixedClock) -> None:
    claim = create_claim(
        store,
        org["employee"].id,
        Category.MEALS,
        "Client dinner",
        Decimal("40.01"),
        clock,
    )
    with pytest.raises(InvalidClaimError, match="meals claims cannot exceed 40.00 USD"):
        submit_claim(store, claim.id, clock)
    assert store.get_claim(claim.id).status is ClaimStatus.DRAFT


def test_meals_at_limit_can_be_submitted(store: Store, org, clock: FixedClock) -> None:
    claim = create_claim(
        store,
        org["employee"].id,
        Category.MEALS,
        "Team lunch",
        Decimal("40.00"),
        clock,
    )
    submitted = submit_claim(store, claim.id, clock)
    assert submitted.status is ClaimStatus.SUBMITTED


def test_travel_over_limit_are_rejected(store: Store, org, clock: FixedClock) -> None:
    claim = create_claim(
        store,
        org["employee"].id,
        Category.TRAVEL,
        "International flight",
        Decimal("500.01"),
        clock,
    )
    with pytest.raises(InvalidClaimError, match="travel claims cannot exceed 500.00 USD"):
        submit_claim(store, claim.id, clock)
    assert store.get_claim(claim.id).status is ClaimStatus.DRAFT


def test_travel_at_limit_can_be_submitted(store: Store, org, clock: FixedClock) -> None:
    claim = create_claim(
        store,
        org["employee"].id,
        Category.TRAVEL,
        "Rail pass",
        Decimal("500.00"),
        clock,
    )
    submitted = submit_claim(store, claim.id, clock)
    assert submitted.status is ClaimStatus.SUBMITTED


def test_office_claims_are_not_blocked_by_meals_or_travel_limits(
    store: Store, org, clock: FixedClock
) -> None:
    claim = create_claim(
        store,
        org["employee"].id,
        Category.OFFICE,
        "Monitor",
        Decimal("120.00"),
        clock,
    )
    submitted = submit_claim(store, claim.id, clock)
    assert submitted.status is ClaimStatus.SUBMITTED


def test_category_limit_uses_converted_usd_amount(
    store: Store, org, clock: FixedClock
) -> None:
    # 38 EUR * 1.08 = 41.04 USD, which is over the meals limit.
    claim = create_claim(
        store,
        org["employee"].id,
        Category.MEALS,
        "Dinner abroad",
        Decimal("38.00"),
        clock,
        currency="EUR",
    )
    assert claim.amount > Decimal("40.00")
    with pytest.raises(InvalidClaimError, match="meals"):
        submit_claim(store, claim.id, clock)
