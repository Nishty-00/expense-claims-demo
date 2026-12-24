"""Mileage claim helpers."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from expenses.claims import create_claim
from expenses.clock import Clock
from expenses.errors import InvalidClaimError
from expenses.models import Category, Claim
from expenses.store import Store

MILEAGE_RATE = Decimal("0.30")
_MAX_DISTANCE_KM = Decimal("1000")
_TWOPLACES = Decimal("0.01")


def create_mileage_claim(
    store: Store,
    employee_id: int,
    distance_km: Decimal | str | int | float,
    description: str,
    clock: Clock,
) -> Claim:
    """Create a draft mileage claim priced at ``MILEAGE_RATE`` per kilometre.

    Distance must be greater than 0 and at most 1000 kilometres. The claim
    amount is ``distance_km * MILEAGE_RATE`` in USD.
    """
    distance = _parse_distance(distance_km)
    if distance <= 0:
        raise InvalidClaimError("Mileage distance must be greater than zero.")
    if distance > _MAX_DISTANCE_KM:
        raise InvalidClaimError("Mileage distance must be 1000 km or less.")

    amount = (distance * MILEAGE_RATE).quantize(_TWOPLACES, rounding=ROUND_HALF_UP)
    return create_claim(
        store,
        employee_id,
        Category.MILEAGE,
        description,
        amount,
        clock,
    )


def _parse_distance(distance_km: Decimal | str | int | float) -> Decimal:
    """Parse ``distance_km`` as a finite Decimal."""
    if distance_km is None:
        raise InvalidClaimError("Mileage distance is required.")
    try:
        parsed = Decimal(str(distance_km))
    except (InvalidOperation, ValueError) as exc:
        raise InvalidClaimError("Mileage distance must be a valid number.") from exc
    if not parsed.is_finite():
        raise InvalidClaimError("Mileage distance must be a valid number.")
    return parsed
