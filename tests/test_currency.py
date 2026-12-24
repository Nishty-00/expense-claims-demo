"""Tests for multi-currency claim conversion."""

from __future__ import annotations

from decimal import Decimal

import pytest

from expenses.claims import create_claim
from expenses.clock import FixedClock
from expenses.currency import EXCHANGE_RATES, convert_to_base
from expenses.errors import InvalidClaimError
from expenses.models import Category
from expenses.store import Store


def test_exchange_rates_include_configured_currencies() -> None:
    assert EXCHANGE_RATES["USD"] == Decimal("1")
    assert "EUR" in EXCHANGE_RATES
    assert "GBP" in EXCHANGE_RATES
    assert "INR" in EXCHANGE_RATES
    assert EXCHANGE_RATES["EUR"] > 0
    assert EXCHANGE_RATES["GBP"] > 0
    assert EXCHANGE_RATES["INR"] > 0


def test_convert_to_base_uses_configured_rates() -> None:
    assert convert_to_base(Decimal("10.00"), "USD") == Decimal("10.00")
    assert convert_to_base(Decimal("10.00"), "EUR") == (
        Decimal("10.00") * EXCHANGE_RATES["EUR"]
    ).quantize(Decimal("0.01"))
    assert convert_to_base(Decimal("10.00"), "gbp") == (
        Decimal("10.00") * EXCHANGE_RATES["GBP"]
    ).quantize(Decimal("0.01"))
    assert convert_to_base(Decimal("100.00"), "INR") == (
        Decimal("100.00") * EXCHANGE_RATES["INR"]
    ).quantize(Decimal("0.01"))


def test_convert_to_base_rounds_half_up_to_cents() -> None:
    # 1.005 USD rounds half up to 1.01; INR 1.25 * 0.012 = 0.015 -> 0.02
    assert convert_to_base(Decimal("1.005"), "USD") == Decimal("1.01")
    assert convert_to_base(Decimal("1.004"), "USD") == Decimal("1.00")
    inr_half = convert_to_base(Decimal("1.25"), "INR")
    assert inr_half == Decimal("0.02")


def test_convert_to_base_rejects_unknown_currency() -> None:
    with pytest.raises(InvalidClaimError, match="Unsupported currency"):
        convert_to_base(Decimal("10.00"), "JPY")


def test_create_claim_stores_original_amount_and_currency(
    store: Store, org, clock: FixedClock
) -> None:
    claim = create_claim(
        store,
        org["employee"].id,
        Category.TRAVEL,
        "Taxi in Berlin",
        Decimal("20.00"),
        clock,
        currency="EUR",
    )
    assert claim.original_amount == Decimal("20.00")
    assert claim.currency == "EUR"
    assert claim.amount == convert_to_base(Decimal("20.00"), "EUR")
    assert claim.amount != claim.original_amount


def test_create_claim_defaults_to_usd(store: Store, org, clock: FixedClock) -> None:
    claim = create_claim(
        store,
        org["employee"].id,
        Category.MEALS,
        "Coffee",
        Decimal("4.50"),
        clock,
    )
    assert claim.currency == "USD"
    assert claim.original_amount == Decimal("4.50")
    assert claim.amount == Decimal("4.50")


def test_create_claim_rejects_unsupported_currency(
    store: Store, org, clock: FixedClock
) -> None:
    with pytest.raises(InvalidClaimError, match="Unsupported currency"):
        create_claim(
            store,
            org["employee"].id,
            Category.OTHER,
            "Souvenir",
            Decimal("9.00"),
            clock,
            currency="CAD",
        )


def test_claim_dataclass_currency_fields_default_on_legacy_construction() -> None:
    from expenses.models import Claim, ClaimStatus

    claim = Claim(
        id=1,
        employee_id=1,
        category=Category.OTHER,
        description="legacy",
        amount=Decimal("3.00"),
        status=ClaimStatus.DRAFT,
    )
    assert claim.original_amount is None
    assert claim.currency == "USD"
