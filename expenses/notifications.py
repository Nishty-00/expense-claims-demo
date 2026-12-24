"""Plain-text message builders for claim lifecycle events."""

from __future__ import annotations

from expenses.models import Claim, Employee


def claim_submitted_message(employee: Employee, claim: Claim) -> str:
    """Build a message announcing that ``employee`` submitted ``claim``."""
    return (
        f"{employee.name} submitted claim #{claim.id} "
        f"({claim.category.value}, {claim.amount} USD): {claim.description}"
    )


def claim_approved_message(employee: Employee, manager: Employee, claim: Claim) -> str:
    """Build a message announcing that ``manager`` approved ``claim``."""
    return (
        f"Claim #{claim.id} for {employee.name} was approved by {manager.name} "
        f"for {claim.amount} USD."
    )


def claim_rejected_message(employee: Employee, manager: Employee, claim: Claim) -> str:
    """Build a message announcing that ``manager`` rejected ``claim``."""
    reason = claim.rejection_reason or "no reason given"
    return (
        f"Claim #{claim.id} for {employee.name} was rejected by {manager.name}: "
        f"{reason}."
    )


def claim_paid_message(employee: Employee, claim: Claim) -> str:
    """Build a message announcing that ``claim`` was marked paid."""
    return (
        f"Claim #{claim.id} for {employee.name} was paid "
        f"({claim.amount} USD)."
    )


def manager_pending_notice(manager: Employee, pending_count: int) -> str:
    """Build a short notice of how many claims await ``manager``."""
    noun = "claim" if pending_count == 1 else "claims"
    return f"{manager.name}, you have {pending_count} {noun} awaiting review."


def approval_queue_digest(manager: Employee, claims: list) -> str:
    """Build a plain-text digest of pending claims for ``manager``.

    ``claims`` is the list returned by
    :func:`expenses.reports.pending_approvals_for_manager`.
    """
    lines = [f"Approval queue for {manager.name}"]
    if not claims:
        lines.append("No claims are awaiting approval.")
        return "\n".join(lines)

    lines.append(f"{len(claims)} claim(s) awaiting approval:")
    for item in claims:
        submitted = item.get("submitted_at")
        submitted_text = submitted.isoformat() if submitted is not None else "unknown"
        lines.append(
            f"- {item['employee_name']}: {item['category']} "
            f"{item['amount']} USD submitted {submitted_text}"
        )
    return "\n".join(lines)
