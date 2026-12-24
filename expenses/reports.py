"""Read-only reports over stored claims."""

from __future__ import annotations

from decimal import Decimal

from expenses.errors import InvalidClaimError
from expenses.models import Claim, ClaimStatus
from expenses.store import Store


def claims_by_status(store: Store, status: ClaimStatus | str) -> list[Claim]:
    """Return claims matching ``status``, ordered by claim identifier."""
    parsed = _parse_status(status)
    return store.claims_with_status(parsed)


def employee_total(store: Store, employee_id: int) -> Decimal:
    """Return the employee's approved and paid claim total in USD.

    Draft, submitted, and rejected claims are excluded. The employee must
    exist even when they have no claims yet.
    """
    store.get_employee(employee_id)
    total = Decimal("0.00")
    for claim in store.claims_for_employee(employee_id):
        if claim.status in (ClaimStatus.APPROVED, ClaimStatus.PAID):
            total += claim.amount
    return total


def _parse_status(status: ClaimStatus | str) -> ClaimStatus:
    """Coerce ``status`` to a :class:`ClaimStatus` enum member."""
    if isinstance(status, ClaimStatus):
        return status
    value = str(status).strip().lower()
    try:
        return ClaimStatus(value)
    except ValueError as exc:
        allowed = ", ".join(item.value for item in ClaimStatus)
        raise InvalidClaimError(
            f"Unknown status {status!r}. Expected one of: {allowed}."
        ) from exc
