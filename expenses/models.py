"""Domain models for employees and expense claims."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional


class Role(str, Enum):
    """Job role used when deciding who may approve or pay a claim."""

    EMPLOYEE = "employee"
    MANAGER = "manager"
    FINANCE_DIRECTOR = "finance_director"


class Category(str, Enum):
    """Supported expense categories on a claim."""

    MEALS = "meals"
    TRAVEL = "travel"
    OFFICE = "office"
    OTHER = "other"


class ClaimStatus(str, Enum):
    """Lifecycle states for an expense claim."""

    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    PAID = "paid"


@dataclass
class Employee:
    """A person who can file claims or act as a manager."""

    id: int
    name: str
    email: str
    team: str
    manager_id: Optional[int]
    role: Role


@dataclass
class Claim:
    """An expense claim filed by an employee. Amounts are stored in USD."""

    id: int
    employee_id: int
    category: Category
    description: str
    amount: Decimal
    status: ClaimStatus
    submitted_at: Optional[datetime] = None
    approved_by: Optional[int] = None
    approved_at: Optional[datetime] = None
    paid_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    original_amount: Optional[Decimal] = None
    currency: str = "USD"
    director_approved_by: Optional[int] = None
    director_approved_at: Optional[datetime] = None
