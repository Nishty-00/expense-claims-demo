"""Create and transition expense claims through their lifecycle."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from expenses.clock import Clock
from expenses.currency import convert_to_base, normalize_currency
from expenses.errors import ApprovalError, InvalidClaimError
from expenses.models import Category, Claim, ClaimStatus, Role
from expenses.store import Store

_TWOPLACES = Decimal("0.01")
_MAX_DESCRIPTION_LENGTH = 500
_MANAGER_APPROVAL_LIMIT = Decimal("1000.00")
_ALLOWED_CATEGORIES = {category.value for category in Category}


def create_claim(
    store: Store,
    employee_id: int,
    category: Category | str,
    description: str,
    amount: Decimal | str | int | float,
    clock: Clock,
    currency: str = "USD",
) -> Claim:
    """Create a draft claim owned by ``employee_id``.

    ``amount`` is interpreted in ``currency``. The claim stores the original
    amount and currency, and ``amount`` is the USD equivalent.
    """
    store.get_employee(employee_id)
    parsed_category = parse_category(category)
    parsed_amount = parse_amount(amount)
    code = normalize_currency(currency)
    converted = convert_to_base(parsed_amount, code)
    _ = clock.now()

    claim = Claim(
        id=store.next_claim_id(),
        employee_id=employee_id,
        category=parsed_category,
        description=description if description is not None else "",
        amount=converted,
        status=ClaimStatus.DRAFT,
        original_amount=parsed_amount,
        currency=code,
    )
    return store.add_claim(claim)


def submit_claim(store: Store, claim_id: int, clock: Clock) -> Claim:
    """Validate a draft claim and move it to submitted.

    Checks draft status, a positive amount, a known category, and a
    non-empty description.
    """
    claim = store.get_claim(claim_id)

    if claim.status is not ClaimStatus.DRAFT:
        raise InvalidClaimError(
            f"Claim {claim_id} cannot be submitted from status {claim.status.value}."
        )

    if claim.amount <= Decimal("0"):
        raise InvalidClaimError("Claim amount must be greater than zero.")

    # Category must be one of the values defined on the Category enum.
    _assert_known_category(claim.category)

    # Remaining field checks run after the category has been accepted so
    # callers see category problems before description problems.
    description = (claim.description or "").strip()
    if not description:
        raise InvalidClaimError("Claim description must not be empty.")
    if len(description) > _MAX_DESCRIPTION_LENGTH:
        raise InvalidClaimError(
            f"Claim description must be {_MAX_DESCRIPTION_LENGTH} characters or fewer."
        )

    # Persist the cleaned description and record the submission timestamp.
    claim.description = description
    claim.status = ClaimStatus.SUBMITTED
    claim.submitted_at = clock.now()
    return store.save_claim(claim)


def approve_claim(
    store: Store,
    claim_id: int,
    manager_id: int,
    clock: Clock,
) -> Claim:
    """Approve a submitted claim when ``manager_id`` is the owner's manager."""
    claim = store.get_claim(claim_id)
    if claim.status is not ClaimStatus.SUBMITTED:
        raise ApprovalError(
            f"Claim {claim_id} cannot be approved from status {claim.status.value}."
        )

    employee = store.get_employee(claim.employee_id)
    manager = store.get_employee(manager_id)
    if employee.manager_id != manager_id:
        raise ApprovalError(
            f"Only the manager of employee {employee.id} may approve claim {claim_id}."
        )
    if manager.role not in (Role.MANAGER, Role.FINANCE_DIRECTOR):
        raise ApprovalError(
            f"Employee {manager_id} does not have a manager role and cannot approve claims."
        )
    if claim.amount > _MANAGER_APPROVAL_LIMIT:
        raise ApprovalError(
            f"Managers may approve claims up to 1000.00 USD; claim {claim_id} is {claim.amount} USD."
        )

    claim.status = ClaimStatus.APPROVED
    claim.approved_by = manager_id
    claim.approved_at = clock.now()
    return store.save_claim(claim)


def approve_as_finance_director(
    store: Store,
    claim_id: int,
    director_id: int,
    clock: Clock,
) -> Claim:
    """Approve a submitted claim as a finance director.

    Records the director identifier and approval time. Used when a claim is
    above the amount a manager may approve.
    """
    claim = store.get_claim(claim_id)
    if claim.status is not ClaimStatus.SUBMITTED:
        raise ApprovalError(
            f"Claim {claim_id} cannot be approved from status {claim.status.value}."
        )

    director = store.get_employee(director_id)
    if director.role is not Role.FINANCE_DIRECTOR:
        raise ApprovalError("Only a finance director may approve this claim.")

    now = clock.now()
    claim.status = ClaimStatus.APPROVED
    claim.approved_by = director_id
    claim.approved_at = now
    claim.director_approved_by = director_id
    claim.director_approved_at = now
    return store.save_claim(claim)


def reject_claim(
    store: Store,
    claim_id: int,
    manager_id: int,
    reason: str,
    clock: Clock,
) -> Claim:
    """Reject a submitted claim and record ``reason``.

    Only the employee's manager may reject. The claim must currently be
    submitted. ``clock`` is accepted so callers can supply a consistent
    time source even though rejection does not stamp a dedicated field.
    """
    claim = store.get_claim(claim_id)
    if claim.status is not ClaimStatus.SUBMITTED:
        raise ApprovalError(
            f"Claim {claim_id} cannot be rejected from status {claim.status.value}."
        )

    employee = store.get_employee(claim.employee_id)
    store.get_employee(manager_id)
    if employee.manager_id != manager_id:
        raise ApprovalError(
            f"Only the manager of employee {employee.id} may reject claim {claim_id}."
        )

    cleaned_reason = (reason or "").strip()
    if not cleaned_reason:
        raise InvalidClaimError("A rejection reason is required.")

    _ = clock.now()
    claim.status = ClaimStatus.REJECTED
    claim.rejection_reason = cleaned_reason
    return store.save_claim(claim)


def mark_paid(
    store: Store,
    claim_id: int,
    actor_id: int,
    clock: Clock,
) -> Claim:
    """Mark an approved claim as paid.

    Only a finance director may record payment. The claim must already be
    approved.
    """
    claim = store.get_claim(claim_id)
    if claim.status is not ClaimStatus.APPROVED:
        raise ApprovalError(
            f"Claim {claim_id} cannot be paid from status {claim.status.value}."
        )

    actor = store.get_employee(actor_id)
    if actor.role is not Role.FINANCE_DIRECTOR:
        raise ApprovalError("Only a finance director may mark a claim as paid.")

    claim.status = ClaimStatus.PAID
    claim.paid_at = clock.now()
    return store.save_claim(claim)


def parse_category(category: Category | str) -> Category:
    """Coerce ``category`` to a :class:`Category` enum member."""
    if isinstance(category, Category):
        return category
    if category is None:
        raise InvalidClaimError("Claim category is required.")
    value = str(category).strip().lower()
    if value not in _ALLOWED_CATEGORIES:
        allowed = ", ".join(sorted(_ALLOWED_CATEGORIES))
        raise InvalidClaimError(
            f"Unknown category {category!r}. Expected one of: {allowed}."
        )
    return Category(value)


def parse_amount(amount: Decimal | str | int | float) -> Decimal:
    """Parse ``amount`` as a USD Decimal quantized to two places."""
    if amount is None:
        raise InvalidClaimError("Claim amount is required.")
    try:
        parsed = Decimal(str(amount))
    except (InvalidOperation, ValueError) as exc:
        raise InvalidClaimError("Claim amount must be a valid number.") from exc
    if not parsed.is_finite():
        raise InvalidClaimError("Claim amount must be a valid number.")
    return parsed.quantize(_TWOPLACES, rounding=ROUND_HALF_UP)


def _assert_known_category(category: Category | str) -> None:
    """Raise if ``category`` is not a member of :class:`Category`."""
    parse_category(category)
