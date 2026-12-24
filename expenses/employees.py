"""Employee registration and manager lookup."""

from __future__ import annotations

from typing import Optional

from expenses.errors import InvalidClaimError, NotFoundError
from expenses.models import Employee, Role
from expenses.store import Store

_ALLOWED_ROLES = {role.value for role in Role}


def register_employee(
    store: Store,
    name: str,
    email: str,
    team: str,
    manager_id: Optional[int] = None,
    role: Role | str = Role.EMPLOYEE,
) -> Employee:
    """Register a new employee and return the stored record."""
    cleaned_name = _require_text(name, "Employee name")
    cleaned_email = _normalize_email(email)
    cleaned_team = _require_text(team, "Team")
    parsed_role = _parse_role(role)

    if store.find_employee_by_email(cleaned_email) is not None:
        raise InvalidClaimError(f"An employee with email {cleaned_email} already exists.")

    if manager_id is not None:
        manager = store.get_employee(manager_id)
        if manager.role not in (Role.MANAGER, Role.FINANCE_DIRECTOR):
            raise InvalidClaimError(
                f"Employee {manager_id} cannot be assigned as a manager."
            )

    employee = Employee(
        id=store.next_employee_id(),
        name=cleaned_name,
        email=cleaned_email,
        team=cleaned_team,
        manager_id=manager_id,
        role=parsed_role,
    )
    return store.add_employee(employee)


def manager_of(store: Store, employee_id: int) -> Optional[Employee]:
    """Return the manager of ``employee_id``, or ``None`` if none is set.

    Raises:
        NotFoundError: If the employee does not exist.
    """
    employee = store.get_employee(employee_id)
    if employee.manager_id is None:
        return None
    return store.get_employee(employee.manager_id)


def _require_text(value: str, label: str) -> str:
    """Return stripped ``value`` or raise if it is empty."""
    if value is None:
        raise InvalidClaimError(f"{label} is required.")
    cleaned = str(value).strip()
    if not cleaned:
        raise InvalidClaimError(f"{label} is required.")
    return cleaned


def _normalize_email(email: str) -> str:
    """Validate and lowercase an email address."""
    cleaned = _require_text(email, "Email").lower()
    if "@" not in cleaned or cleaned.startswith("@") or cleaned.endswith("@"):
        raise InvalidClaimError("Email must contain a local part and a domain.")
    local, _, domain = cleaned.partition("@")
    if not local or "." not in domain:
        raise InvalidClaimError("Email must contain a local part and a domain.")
    return cleaned


def _parse_role(role: Role | str) -> Role:
    """Coerce ``role`` to a :class:`Role` enum member."""
    if isinstance(role, Role):
        return role
    value = str(role).strip().lower()
    if value not in _ALLOWED_ROLES:
        raise InvalidClaimError(
            f"Unknown role {role!r}. Expected one of: {', '.join(sorted(_ALLOWED_ROLES))}."
        )
    return Role(value)
