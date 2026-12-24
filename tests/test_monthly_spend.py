"""Tests for monthly spend totals by category."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from expenses.claims import approve_claim, create_claim, mark_paid, reject_claim, submit_claim
from expenses.clock import FixedClock
from expenses.models import Category
from expenses.reports import monthly_spend_by_category
from expenses.store import Store


def _approve(
    store: Store,
    org,
    clock: FixedClock,
    category: Category,
    amount: str,
    currency: str = "USD",
):
    claim = create_claim(
        store,
        org["employee"].id,
        category,
        f"{category.value} {amount}",
        amount,
        clock,
        currency=currency,
    )
    submit_claim(store, claim.id, clock)
    return approve_claim(store, claim.id, org["manager"].id, clock)


def test_monthly_spend_totals_approved_and_paid_converted_amounts(
    store: Store, org, clock: FixedClock
) -> None:
    meals = _approve(store, org, clock, Category.MEALS, "20.00")
    travel = _approve(store, org, clock, Category.TRAVEL, "10.00", currency="EUR")
    paid = _approve(store, org, clock, Category.OFFICE, "8.00")
    mark_paid(store, paid.id, org["director"].id, clock)

    submitted = create_claim(
        store, org["employee"].id, Category.OTHER, "Pending", "50.00", clock
    )
    submit_claim(store, submitted.id, clock)
    rejected = create_claim(
        store, org["employee"].id, Category.MEALS, "Rejected meal", "12.00", clock
    )
    submit_claim(store, rejected.id, clock)
    reject_claim(store, rejected.id, org["manager"].id, "No", clock)

    totals = monthly_spend_by_category(store, 2026, 3)
    assert totals["meals"] == Decimal("20.00")
    assert totals["travel"] == travel.amount
    assert totals["office"] == Decimal("8.00")
    assert meals.amount == Decimal("20.00")
    assert "other" not in totals


def test_monthly_spend_omits_empty_categories(
    store: Store, org, clock: FixedClock
) -> None:
    _approve(store, org, clock, Category.MEALS, "9.00")
    totals = monthly_spend_by_category(store, 2026, 3)
    assert list(totals) == ["meals"]
    assert "travel" not in totals
    assert "office" not in totals
    assert "other" not in totals


def test_monthly_spend_sorted_by_total_descending(
    store: Store, org, clock: FixedClock
) -> None:
    _approve(store, org, clock, Category.MEALS, "10.00")
    _approve(store, org, clock, Category.TRAVEL, "40.00")
    _approve(store, org, clock, Category.OFFICE, "25.00")
    totals = monthly_spend_by_category(store, 2026, 3)
    assert list(totals.items()) == [
        ("travel", Decimal("40.00")),
        ("office", Decimal("25.00")),
        ("meals", Decimal("10.00")),
    ]


def test_monthly_spend_filters_by_year_and_month(
    store: Store, org, clock: FixedClock
) -> None:
    _approve(store, org, clock, Category.MEALS, "11.00")
    clock.set(datetime(2026, 4, 2, 9, 0, tzinfo=timezone.utc))
    _approve(store, org, clock, Category.TRAVEL, "22.00")

    march = monthly_spend_by_category(store, 2026, 3)
    april = monthly_spend_by_category(store, 2026, 4)
    assert march == {"meals": Decimal("11.00")}
    assert april == {"travel": Decimal("22.00")}
    assert monthly_spend_by_category(store, 2025, 3) == {}
