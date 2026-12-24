"""Read-only reports over stored claims."""

from __future__ import annotations

from decimal import Decimal

from expenses.errors import InvalidClaimError
from expenses.models import Category, Claim, ClaimStatus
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


def monthly_spend_by_category(
    store: Store, year: int, month: int
) -> dict[str, Decimal]:
    """Return approved and paid totals per category for a calendar month.

    Totals use the converted USD amount. Categories with no matching claims
    are omitted. Results are ordered by total descending.
    """
    if month < 1 or month > 12:
        raise InvalidClaimError("Month must be between 1 and 12.")

    totals: dict[str, Decimal] = {}
    for claim in store.list_claims():
        if claim.status not in (ClaimStatus.APPROVED, ClaimStatus.PAID):
            continue
        stamp = claim.approved_at or claim.submitted_at
        if stamp is None or stamp.year != year or stamp.month != month:
            continue
        key = claim.category.value if isinstance(claim.category, Category) else str(claim.category)
        totals[key] = totals.get(key, Decimal("0.00")) + claim.amount

    ordered = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    return {category: total for category, total in ordered}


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
