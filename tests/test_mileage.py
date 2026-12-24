"""Tests for mileage claims."""

from __future__ import annotations

from decimal import Decimal

import pytest

from expenses.clock import FixedClock
from expenses.errors import InvalidClaimError
from expenses.mileage import MILEAGE_RATE, create_mileage_claim
from expenses.models import Category, ClaimStatus
from expenses.store import Store


def test_mileage_rate_is_thirty_cents() -> None:
    assert MILEAGE_RATE == Decimal("0.30")


def test_create_mileage_claim_sets_amount_and_category(
    store: Store, org, clock: FixedClock
) -> None:
    claim = create_mileage_claim(
        store,
        org["employee"].id,
        Decimal("12.5"),
        "Client site visit",
        clock,
    )
    assert claim.status is ClaimStatus.DRAFT
    assert claim.category is Category.MILEAGE
    assert claim.amount == Decimal("3.75")
    assert claim.original_amount == Decimal("3.75")
    assert claim.currency == "USD"
    assert claim.description == "Client site visit"


def test_create_mileage_claim_rejects_non_positive_distance(
    store: Store, org, clock: FixedClock
) -> None:
    with pytest.raises(InvalidClaimError, match="greater than zero"):
        create_mileage_claim(store, org["employee"].id, 0, "Zero", clock)
    with pytest.raises(InvalidClaimError, match="greater than zero"):
        create_mileage_claim(store, org["employee"].id, "-3", "Negative", clock)


def test_create_mileage_claim_rejects_distance_above_limit(
    store: Store, org, clock: FixedClock
) -> None:
    with pytest.raises(InvalidClaimError, match="1000 km"):
        create_mileage_claim(
            store, org["employee"].id, Decimal("1000.01"), "Too far", clock
        )


def test_create_mileage_claim_accepts_upper_bound(
    store: Store, org, clock: FixedClock
) -> None:
    claim = create_mileage_claim(
        store, org["employee"].id, Decimal("1000"), "Long trip", clock
    )
    assert claim.amount == Decimal("300.00")
    assert claim.category is Category.MILEAGE
