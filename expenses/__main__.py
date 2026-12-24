"""Run a short end-to-end demonstration of the expense claims flow."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from expenses.claims import approve_claim, create_claim, mark_paid, submit_claim
from expenses.clock import FixedClock
from expenses.employees import manager_of, register_employee
from expenses.models import Category, ClaimStatus, Role
from expenses.notifications import (
    claim_approved_message,
    claim_paid_message,
    claim_submitted_message,
    manager_pending_notice,
)
from expenses.reports import claims_by_status, employee_total
from expenses.store import Store


def run_demo() -> None:
    """Register staff, process sample claims, and print a summary."""
    store = Store()
    clock = FixedClock(datetime(2026, 3, 12, 9, 0, tzinfo=timezone.utc))

    director = register_employee(
        store,
        name="Priya Shah",
        email="priya.shah@examplecorp.com",
        team="Finance",
        role=Role.FINANCE_DIRECTOR,
    )
    manager = register_employee(
        store,
        name="Luis Ortega",
        email="luis.ortega@examplecorp.com",
        team="Operations",
        manager_id=director.id,
        role=Role.MANAGER,
    )
    employee = register_employee(
        store,
        name="Mei Chen",
        email="mei.chen@examplecorp.com",
        team="Operations",
        manager_id=manager.id,
        role=Role.EMPLOYEE,
    )

    meals = create_claim(
        store,
        employee.id,
        Category.MEALS,
        "Team lunch after site visit",
        Decimal("42.50"),
        clock,
    )
    travel = create_claim(
        store,
        employee.id,
        Category.TRAVEL,
        "Train to regional office",
        Decimal("86.00"),
        clock,
    )
    office = create_claim(
        store,
        employee.id,
        Category.OFFICE,
        "Replacement notebook",
        Decimal("12.99"),
        clock,
    )

    clock.advance(hours=2)
    submit_claim(store, meals.id, clock)
    submit_claim(store, travel.id, clock, receipt_ref="RCPT-TRAVEL-1")
    print(claim_submitted_message(employee, store.get_claim(meals.id)))
    print(claim_submitted_message(employee, store.get_claim(travel.id)))

    pending = claims_by_status(store, ClaimStatus.SUBMITTED)
    print(manager_pending_notice(manager, len(pending)))

    clock.advance(hours=1)
    approve_claim(store, meals.id, manager.id, clock)
    print(claim_approved_message(employee, manager, store.get_claim(meals.id)))

    clock.advance(days=1)
    mark_paid(store, meals.id, director.id, clock)
    print(claim_paid_message(employee, store.get_claim(meals.id)))

    # The office claim stays in draft; the travel claim stays submitted.
    _ = office

    boss = manager_of(store, employee.id)
    print(f"Mei Chen reports to {boss.name if boss else 'nobody'}.")
    print(f"Approved+paid total for Mei Chen: {employee_total(store, employee.id)} USD")
    print("Submitted claims still open:")
    for claim in claims_by_status(store, ClaimStatus.SUBMITTED):
        print(f"  #{claim.id} {claim.category.value} {claim.amount} USD")
    print("Draft claims:")
    for claim in claims_by_status(store, ClaimStatus.DRAFT):
        print(f"  #{claim.id} {claim.category.value} {claim.amount} USD")


def main() -> None:
    """CLI entry point."""
    run_demo()


if __name__ == "__main__":
    main()
