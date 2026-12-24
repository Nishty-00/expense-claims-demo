"""Tests for claim creation and lifecycle transitions."""

from __future__ import annotations

from decimal import Decimal

import pytest

from expenses.claims import (
    approve_claim,
    create_claim,
    mark_paid,
    parse_amount,
    parse_category,
    reject_claim,
    submit_claim,
)
from expenses.clock import FixedClock
from expenses.errors import ApprovalError, InvalidClaimError, NotFoundError
from expenses.models import Category, ClaimStatus, Role
from expenses.store import Store


def test_create_claim_starts_as_draft(store: Store, org, clock: FixedClock) -> None:
    employee = org["employee"]
    claim = create_claim(
        store,
        employee.id,
        "travel",
        "Taxi to airport",
        "31.5",
        clock,
    )
    assert claim.id == 1
    assert claim.status is ClaimStatus.DRAFT
    assert claim.category is Category.TRAVEL
    assert claim.amount == Decimal("31.50")
    assert claim.submitted_at is None


def test_create_claim_unknown_employee_raises(store: Store, clock: FixedClock) -> None:
    with pytest.raises(NotFoundError):
        create_claim(store, 9, Category.MEALS, "Lunch", "10.00", clock)


def test_create_claim_unknown_category_raises(store: Store, org, clock: FixedClock) -> None:
    with pytest.raises(InvalidClaimError, match="Unknown category"):
        create_claim(store, org["employee"].id, "lodging", "Hotel", "80", clock)


def test_create_claim_invalid_amount_raises(store: Store, org, clock: FixedClock) -> None:
    with pytest.raises(InvalidClaimError, match="valid number"):
        create_claim(store, org["employee"].id, Category.MEALS, "Lunch", "abc", clock)


def test_submit_claim_sets_status_and_timestamp(
    store: Store, org, clock: FixedClock, draft_claim
) -> None:
    submitted = submit_claim(store, draft_claim.id, clock)
    assert submitted.status is ClaimStatus.SUBMITTED
    assert submitted.submitted_at == clock.now()
    assert submitted.description == "Client lunch"


def test_submit_claim_rejects_non_positive_amount(
    store: Store, org, clock: FixedClock
) -> None:
    claim = create_claim(
        store, org["employee"].id, Category.MEALS, "Free sample", "0.00", clock
    )
    with pytest.raises(InvalidClaimError, match="greater than zero"):
        submit_claim(store, claim.id, clock)


def test_submit_claim_rejects_negative_amount(
    store: Store, org, clock: FixedClock
) -> None:
    claim = create_claim(
        store, org["employee"].id, Category.OTHER, "Adjustment", "-4.00", clock
    )
    with pytest.raises(InvalidClaimError, match="greater than zero"):
        submit_claim(store, claim.id, clock)


def test_submit_claim_rejects_empty_description(
    store: Store, org, clock: FixedClock
) -> None:
    claim = create_claim(
        store, org["employee"].id, Category.OFFICE, "   ", "8.00", clock
    )
    with pytest.raises(InvalidClaimError, match="description must not be empty"):
        submit_claim(store, claim.id, clock)


def test_submit_claim_rejects_overlong_description(
    store: Store, org, clock: FixedClock
) -> None:
    claim = create_claim(
        store,
        org["employee"].id,
        Category.OFFICE,
        "x" * 501,
        "8.00",
        clock,
    )
    with pytest.raises(InvalidClaimError, match="500 characters"):
        submit_claim(store, claim.id, clock)


def test_submit_claim_rejects_already_submitted(
    store: Store, clock: FixedClock, draft_claim
) -> None:
    submit_claim(store, draft_claim.id, clock)
    with pytest.raises(InvalidClaimError, match="cannot be submitted"):
        submit_claim(store, draft_claim.id, clock)


def test_submit_missing_claim_raises(store: Store, clock: FixedClock) -> None:
    with pytest.raises(NotFoundError):
        submit_claim(store, 44, clock)


def test_approve_claim_by_manager(
    store: Store, org, clock: FixedClock, draft_claim
) -> None:
    submit_claim(store, draft_claim.id, clock)
    clock.advance(hours=1)
    approved = approve_claim(store, draft_claim.id, org["manager"].id, clock)
    assert approved.status is ClaimStatus.APPROVED
    assert approved.approved_by == org["manager"].id
    assert approved.approved_at == clock.now()


def test_approve_claim_requires_submitted_status(
    store: Store, org, clock: FixedClock, draft_claim
) -> None:
    with pytest.raises(ApprovalError, match="cannot be approved"):
        approve_claim(store, draft_claim.id, org["manager"].id, clock)


def test_approve_claim_rejects_non_manager(
    store: Store, org, clock: FixedClock, draft_claim
) -> None:
    submit_claim(store, draft_claim.id, clock)
    with pytest.raises(ApprovalError, match="Only the manager"):
        approve_claim(store, draft_claim.id, org["other"].id, clock)


def test_approve_claim_rejects_wrong_manager(
    store: Store, org, clock: FixedClock, draft_claim
) -> None:
    submit_claim(store, draft_claim.id, clock)
    with pytest.raises(ApprovalError, match="Only the manager"):
        approve_claim(store, draft_claim.id, org["director"].id, clock)


def test_reject_claim_records_reason(
    store: Store, org, clock: FixedClock, draft_claim
) -> None:
    submit_claim(store, draft_claim.id, clock)
    rejected = reject_claim(
        store, draft_claim.id, org["manager"].id, "Missing detail", clock
    )
    assert rejected.status is ClaimStatus.REJECTED
    assert rejected.rejection_reason == "Missing detail"


def test_reject_claim_requires_reason(
    store: Store, org, clock: FixedClock, draft_claim
) -> None:
    submit_claim(store, draft_claim.id, clock)
    with pytest.raises(InvalidClaimError, match="rejection reason"):
        reject_claim(store, draft_claim.id, org["manager"].id, "  ", clock)


def test_reject_claim_requires_manager(
    store: Store, org, clock: FixedClock, draft_claim
) -> None:
    submit_claim(store, draft_claim.id, clock)
    with pytest.raises(ApprovalError, match="Only the manager"):
        reject_claim(store, draft_claim.id, org["employee"].id, "No", clock)


def test_mark_paid_by_finance_director(
    store: Store, org, clock: FixedClock, draft_claim
) -> None:
    submit_claim(store, draft_claim.id, clock)
    approve_claim(store, draft_claim.id, org["manager"].id, clock)
    clock.advance(days=1)
    paid = mark_paid(store, draft_claim.id, org["director"].id, clock)
    assert paid.status is ClaimStatus.PAID
    assert paid.paid_at == clock.now()


def test_mark_paid_requires_approved_status(
    store: Store, org, clock: FixedClock, draft_claim
) -> None:
    submit_claim(store, draft_claim.id, clock)
    with pytest.raises(ApprovalError, match="cannot be paid"):
        mark_paid(store, draft_claim.id, org["director"].id, clock)


def test_mark_paid_requires_finance_director(
    store: Store, org, clock: FixedClock, draft_claim
) -> None:
    submit_claim(store, draft_claim.id, clock)
    approve_claim(store, draft_claim.id, org["manager"].id, clock)
    with pytest.raises(ApprovalError, match="finance director"):
        mark_paid(store, draft_claim.id, org["manager"].id, clock)


def test_parse_category_accepts_enum_and_string() -> None:
    assert parse_category(Category.OFFICE) is Category.OFFICE
    assert parse_category("Meals") is Category.MEALS


def test_parse_amount_quantizes_half_up() -> None:
    assert parse_amount("1.225") == Decimal("1.23")
    assert parse_amount(2) == Decimal("2.00")


def test_manager_role_is_required_to_approve(
    store: Store, clock: FixedClock
) -> None:
    from expenses.employees import register_employee

    boss = register_employee(
        store, "Pat", "pat@examplecorp.com", "Ops", role=Role.EMPLOYEE
    )
    worker = register_employee(
        store,
        "Sam",
        "sam@examplecorp.com",
        "Ops",
        manager_id=None,
        role=Role.EMPLOYEE,
    )
    # Manually point the worker at a peer who is not a manager.
    worker.manager_id = boss.id
    claim = create_claim(store, worker.id, Category.MEALS, "Coffee", "6.00", clock)
    submit_claim(store, claim.id, clock)
    with pytest.raises(ApprovalError, match="does not have a manager role"):
        approve_claim(store, claim.id, boss.id, clock)
