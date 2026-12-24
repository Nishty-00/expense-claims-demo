"""Shared fixtures for the expense claims test suite."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

import pytest

from expenses.claims import create_claim
from expenses.clock import FixedClock
from expenses.employees import register_employee
from expenses.models import Category, Role
from expenses.store import Store


@pytest.fixture
def store() -> Store:
    """Return an empty in-memory store."""
    return Store()


@pytest.fixture
def clock() -> FixedClock:
    """Return a deterministic clock fixed at 2026-03-12 09:00 UTC."""
    return FixedClock(datetime(2026, 3, 12, 9, 0, tzinfo=timezone.utc))


@pytest.fixture
def org(store: Store) -> dict[str, object]:
    """Register a finance director, a manager, and two employees."""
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
    other = register_employee(
        store,
        name="Noah Patel",
        email="noah.patel@examplecorp.com",
        team="Sales",
        manager_id=manager.id,
        role=Role.EMPLOYEE,
    )
    return {
        "director": director,
        "manager": manager,
        "employee": employee,
        "other": other,
    }


@pytest.fixture
def draft_claim(store: Store, org: dict[str, object], clock: FixedClock):
    """Create a meals draft for the primary employee."""
    employee = org["employee"]
    return create_claim(
        store,
        employee.id,
        Category.MEALS,
        "Client lunch",
        Decimal("24.00"),
        clock,
    )
