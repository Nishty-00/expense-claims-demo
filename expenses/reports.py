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


def pending_approvals_for_manager(store: Store, manager_id: int) -> list[dict]:
    """Return submitted claims awaiting ``manager_id``'s approval.

    Only claims owned by the manager's direct reports are included. Results
    are sorted by converted USD amount, highest first. Each item contains
    the employee name, category, amount, and submitted timestamp.
    """
    store.get_employee(manager_id)
    report_ids = {
        employee.id
        for employee in store.list_employees()
        if employee.manager_id == manager_id
    }
    pending: list[dict] = []
    for claim in store.claims_with_status(ClaimStatus.SUBMITTED):
        if claim.employee_id not in report_ids:
            continue
        employee = store.get_employee(claim.employee_id)
        pending.append(
            {
                "claim_id": claim.id,
                "employee_id": employee.id,
                "employee_name": employee.name,
                "category": claim.category.value,
                "amount": claim.amount,
                "submitted_at": claim.submitted_at,
            }
        )
    pending.sort(key=lambda item: (-item["amount"], item["claim_id"]))
    return pending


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
