"""In-memory persistence for employees and claims."""

from __future__ import annotations

from typing import Iterable, Optional

from expenses.errors import NotFoundError
from expenses.models import Claim, ClaimStatus, Employee


class Store:
    """In-memory collections with monotonically increasing identifiers."""

    def __init__(self) -> None:
        """Create an empty store."""
        self._employees: dict[int, Employee] = {}
        self._claims: dict[int, Claim] = {}
        self._next_employee_id = 1
        self._next_claim_id = 1

    def next_employee_id(self) -> int:
        """Allocate and return the next employee identifier."""
        assigned = self._next_employee_id
        self._next_employee_id += 1
        return assigned

    def next_claim_id(self) -> int:
        """Allocate and return the next claim identifier."""
        assigned = self._next_claim_id
        self._next_claim_id += 1
        return assigned

    def add_employee(self, employee: Employee) -> Employee:
        """Insert ``employee`` keyed by its identifier."""
        self._employees[employee.id] = employee
        return employee

    def get_employee(self, employee_id: int) -> Employee:
        """Return the employee with ``employee_id`` or raise NotFoundError."""
        try:
            return self._employees[employee_id]
        except KeyError as exc:
            raise NotFoundError(f"Employee {employee_id} was not found.") from exc

    def find_employee_by_email(self, email: str) -> Optional[Employee]:
        """Return the employee whose email matches ``email``, if any."""
        needle = email.strip().lower()
        for employee in self._employees.values():
            if employee.email.lower() == needle:
                return employee
        return None

    def list_employees(self) -> list[Employee]:
        """Return employees ordered by identifier."""
        return [self._employees[key] for key in sorted(self._employees)]

    def add_claim(self, claim: Claim) -> Claim:
        """Insert ``claim`` keyed by its identifier."""
        self._claims[claim.id] = claim
        return claim

    def get_claim(self, claim_id: int) -> Claim:
        """Return the claim with ``claim_id`` or raise NotFoundError."""
        try:
            return self._claims[claim_id]
        except KeyError as exc:
            raise NotFoundError(f"Claim {claim_id} was not found.") from exc

    def save_claim(self, claim: Claim) -> Claim:
        """Replace a previously stored claim with the updated instance."""
        if claim.id not in self._claims:
            raise NotFoundError(f"Claim {claim.id} was not found.")
        self._claims[claim.id] = claim
        return claim

    def list_claims(self) -> list[Claim]:
        """Return claims ordered by identifier."""
        return [self._claims[key] for key in sorted(self._claims)]

    def claims_for_employee(self, employee_id: int) -> list[Claim]:
        """Return claims owned by ``employee_id``, ordered by identifier."""
        return [
            claim
            for claim in self.list_claims()
            if claim.employee_id == employee_id
        ]

    def claims_with_status(self, status: ClaimStatus) -> list[Claim]:
        """Return claims whose status equals ``status``."""
        return [claim for claim in self.list_claims() if claim.status is status]

    def employee_ids(self) -> Iterable[int]:
        """Return the identifiers currently stored for employees."""
        return tuple(self._employees)

    def claim_count(self) -> int:
        """Return the number of stored claims."""
        return len(self._claims)

    def employee_count(self) -> int:
        """Return the number of stored employees."""
        return len(self._employees)
