"""Tests for the in-memory store and clock implementations."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

import pytest

from expenses.clock import Clock, FixedClock, SystemClock
from expenses.errors import NotFoundError
from expenses.models import Category, Claim, ClaimStatus, Employee, Role
from expenses.store import Store


def test_store_assigns_sequential_employee_ids(store: Store) -> None:
    first = store.next_employee_id()
    second = store.next_employee_id()
    assert first == 1
    assert second == 2


def test_store_assigns_sequential_claim_ids(store: Store) -> None:
    assert store.next_claim_id() == 1
    assert store.next_claim_id() == 2
    assert store.next_claim_id() == 3


def test_get_missing_employee_raises(store: Store) -> None:
    with pytest.raises(NotFoundError, match="Employee 99"):
        store.get_employee(99)


def test_get_missing_claim_raises(store: Store) -> None:
    with pytest.raises(NotFoundError, match="Claim 7"):
        store.get_claim(7)


def test_save_unknown_claim_raises(store: Store) -> None:
    claim = Claim(
        id=42,
        employee_id=1,
        category=Category.OTHER,
        description="orphan",
        amount=Decimal("1.00"),
        status=ClaimStatus.DRAFT,
    )
    with pytest.raises(NotFoundError):
        store.save_claim(claim)


def test_list_employees_and_claims_are_ordered(store: Store) -> None:
    store.add_employee(
        Employee(2, "B", "b@examplecorp.com", "T", None, Role.EMPLOYEE)
    )
    store.add_employee(
        Employee(1, "A", "a@examplecorp.com", "T", None, Role.MANAGER)
    )
    names = [employee.name for employee in store.list_employees()]
    assert names == ["A", "B"]
    assert store.employee_count() == 2
    assert store.claim_count() == 0


def test_find_employee_by_email_is_case_insensitive(store: Store) -> None:
    store.add_employee(
        Employee(1, "Mei", "Mei.Chen@ExampleCorp.com", "Ops", None, Role.EMPLOYEE)
    )
    found = store.find_employee_by_email("mei.chen@examplecorp.com")
    assert found is not None
    assert found.name == "Mei"
    assert store.find_employee_by_email("missing@examplecorp.com") is None


def test_system_clock_returns_aware_utc() -> None:
    instant = SystemClock().now()
    assert instant.tzinfo is not None
    assert instant.utcoffset() == timezone.utc.utcoffset(instant)


def test_fixed_clock_returns_configured_instant() -> None:
    start = datetime(2026, 1, 2, 3, 4, tzinfo=timezone.utc)
    clock = FixedClock(start)
    assert clock.now() == start
    assert isinstance(clock, Clock)


def test_fixed_clock_advance_and_set() -> None:
    clock = FixedClock(datetime(2026, 1, 1, tzinfo=timezone.utc))
    later = clock.advance(days=1, hours=2)
    assert later == datetime(2026, 1, 2, 2, 0, tzinfo=timezone.utc)
    clock.set(datetime(2026, 6, 1, 12, 0))
    assert clock.now() == datetime(2026, 6, 1, 12, 0, tzinfo=timezone.utc)


def test_claims_for_employee_filters_owner(store: Store) -> None:
    store.add_claim(
        Claim(1, 1, Category.MEALS, "a", Decimal("1.00"), ClaimStatus.DRAFT)
    )
    store.add_claim(
        Claim(2, 2, Category.TRAVEL, "b", Decimal("2.00"), ClaimStatus.DRAFT)
    )
    owned = store.claims_for_employee(1)
    assert len(owned) == 1
    assert owned[0].id == 1
    assert store.claims_with_status(ClaimStatus.DRAFT)[1].id == 2
