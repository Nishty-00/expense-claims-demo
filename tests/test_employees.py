"""Tests for employee registration and manager lookup."""

from __future__ import annotations

import pytest

from expenses.employees import manager_of, register_employee
from expenses.errors import InvalidClaimError, NotFoundError
from expenses.models import Role
from expenses.store import Store


def test_register_employee_assigns_id_and_normalizes_email(store: Store) -> None:
    employee = register_employee(
        store,
        name="  Mei Chen  ",
        email="Mei.Chen@ExampleCorp.com",
        team=" Operations ",
        role="employee",
    )
    assert employee.id == 1
    assert employee.name == "Mei Chen"
    assert employee.email == "mei.chen@examplecorp.com"
    assert employee.team == "Operations"
    assert employee.role is Role.EMPLOYEE
    assert employee.manager_id is None


def test_register_employee_with_manager(store: Store) -> None:
    manager = register_employee(
        store, "Luis", "luis@examplecorp.com", "Ops", role=Role.MANAGER
    )
    employee = register_employee(
        store,
        "Mei",
        "mei@examplecorp.com",
        "Ops",
        manager_id=manager.id,
        role=Role.EMPLOYEE,
    )
    assert employee.manager_id == manager.id
    assert manager_of(store, employee.id) == manager


def test_manager_of_returns_none_when_unset(store: Store) -> None:
    director = register_employee(
        store,
        "Priya",
        "priya@examplecorp.com",
        "Finance",
        role=Role.FINANCE_DIRECTOR,
    )
    assert manager_of(store, director.id) is None


def test_duplicate_email_is_rejected(store: Store) -> None:
    register_employee(store, "A", "same@examplecorp.com", "Ops")
    with pytest.raises(InvalidClaimError, match="already exists"):
        register_employee(store, "B", "SAME@examplecorp.com", "Ops")


def test_blank_name_is_rejected(store: Store) -> None:
    with pytest.raises(InvalidClaimError, match="Employee name"):
        register_employee(store, "   ", "a@examplecorp.com", "Ops")


def test_invalid_email_is_rejected(store: Store) -> None:
    with pytest.raises(InvalidClaimError, match="Email"):
        register_employee(store, "A", "not-an-email", "Ops")


def test_unknown_role_is_rejected(store: Store) -> None:
    with pytest.raises(InvalidClaimError, match="Unknown role"):
        register_employee(store, "A", "a@examplecorp.com", "Ops", role="intern")


def test_unknown_manager_is_rejected(store: Store) -> None:
    with pytest.raises(NotFoundError):
        register_employee(
            store, "A", "a@examplecorp.com", "Ops", manager_id=99
        )


def test_employee_cannot_be_assigned_as_manager(store: Store) -> None:
    peer = register_employee(store, "A", "a@examplecorp.com", "Ops")
    with pytest.raises(InvalidClaimError, match="cannot be assigned as a manager"):
        register_employee(
            store, "B", "b@examplecorp.com", "Ops", manager_id=peer.id
        )


def test_manager_of_missing_employee_raises(store: Store) -> None:
    with pytest.raises(NotFoundError):
        manager_of(store, 5)


def test_finance_director_may_manage_a_manager(store: Store) -> None:
    director = register_employee(
        store, "Priya", "priya@examplecorp.com", "Finance", role=Role.FINANCE_DIRECTOR
    )
    manager = register_employee(
        store,
        "Luis",
        "luis@examplecorp.com",
        "Ops",
        manager_id=director.id,
        role=Role.MANAGER,
    )
    assert manager_of(store, manager.id).id == director.id
