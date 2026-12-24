"""Tests for reports, notifications, and the demo entry point."""

from __future__ import annotations

from decimal import Decimal

import pytest

from expenses.claims import approve_claim, create_claim, mark_paid, reject_claim, submit_claim
from expenses.clock import FixedClock
from expenses.errors import InvalidClaimError, NotFoundError
from expenses.models import Category, ClaimStatus
from expenses.notifications import (
    claim_approved_message,
    claim_paid_message,
    claim_rejected_message,
    claim_submitted_message,
    manager_pending_notice,
)
from expenses.reports import claims_by_status, employee_total
from expenses.store import Store
from expenses.__main__ import run_demo


def _submitted(store: Store, org, clock: FixedClock, amount: str, category=Category.MEALS):
    claim = create_claim(
        store,
        org["employee"].id,
        category,
        f"Expense {amount}",
        amount,
        clock,
    )
    return submit_claim(store, claim.id, clock)


def test_claims_by_status_filters_and_orders(
    store: Store, org, clock: FixedClock
) -> None:
    first = _submitted(store, org, clock, "10.00")
    draft = create_claim(
        store, org["employee"].id, Category.OFFICE, "Pens", "3.00", clock
    )
    second = _submitted(store, org, clock, "11.00", Category.TRAVEL)
    submitted = claims_by_status(store, ClaimStatus.SUBMITTED)
    assert [claim.id for claim in submitted] == [first.id, second.id]
    drafts = claims_by_status(store, "draft")
    assert [claim.id for claim in drafts] == [draft.id]


def test_claims_by_status_rejects_unknown_status(store: Store) -> None:
    with pytest.raises(InvalidClaimError, match="Unknown status"):
        claims_by_status(store, "archived")


def test_employee_total_includes_approved_and_paid_only(
    store: Store, org, clock: FixedClock
) -> None:
    approved = _submitted(store, org, clock, "20.00")
    approve_claim(store, approved.id, org["manager"].id, clock)

    paid = _submitted(store, org, clock, "15.50")
    approve_claim(store, paid.id, org["manager"].id, clock)
    mark_paid(store, paid.id, org["director"].id, clock)

    rejected = _submitted(store, org, clock, "9.00")
    reject_claim(store, rejected.id, org["manager"].id, "Duplicate", clock)

    _submitted(store, org, clock, "7.00")
    create_claim(store, org["employee"].id, Category.OTHER, "Draft", "4.00", clock)

    assert employee_total(store, org["employee"].id) == Decimal("35.50")


def test_employee_total_unknown_employee_raises(store: Store) -> None:
    with pytest.raises(NotFoundError):
        employee_total(store, 12)


def test_employee_total_is_zero_without_claims(store: Store, org) -> None:
    assert employee_total(store, org["other"].id) == Decimal("0.00")


def test_notification_builders_include_identifiers(
    store: Store, org, clock: FixedClock
) -> None:
    claim = _submitted(store, org, clock, "18.00")
    submitted = claim_submitted_message(org["employee"], claim)
    assert "Mei Chen" in submitted
    assert f"#{claim.id}" in submitted
    assert "18.00" in submitted

    approve_claim(store, claim.id, org["manager"].id, clock)
    approved_claim = store.get_claim(claim.id)
    approved = claim_approved_message(org["employee"], org["manager"], approved_claim)
    assert "Luis Ortega" in approved
    assert "approved" in approved

    mark_paid(store, claim.id, org["director"].id, clock)
    paid = claim_paid_message(org["employee"], store.get_claim(claim.id))
    assert "paid" in paid


def test_rejected_notification_includes_reason(
    store: Store, org, clock: FixedClock
) -> None:
    claim = _submitted(store, org, clock, "5.00")
    reject_claim(store, claim.id, org["manager"].id, "Out of policy", clock)
    message = claim_rejected_message(
        org["employee"], org["manager"], store.get_claim(claim.id)
    )
    assert "Out of policy" in message
    assert "rejected" in message


def test_manager_pending_notice_pluralizes() -> None:
    from expenses.models import Employee, Role

    manager = Employee(1, "Luis Ortega", "luis@examplecorp.com", "Ops", None, Role.MANAGER)
    assert "1 claim awaiting" in manager_pending_notice(manager, 1)
    assert "2 claims awaiting" in manager_pending_notice(manager, 2)


def test_run_demo_executes_without_error(capsys) -> None:
    run_demo()
    output = capsys.readouterr().out
    assert "Mei Chen" in output
    assert "Approved+paid total" in output
    assert "Submitted claims still open" in output
