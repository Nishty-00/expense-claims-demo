"""Domain errors raised by the expense claims application."""

from __future__ import annotations


class ExpenseError(Exception):
    """Base class for all expense-application errors."""


class NotFoundError(ExpenseError):
    """Raised when an employee or claim identifier does not exist."""


class InvalidClaimError(ExpenseError):
    """Raised when a claim fails validation or is in the wrong state."""


class ApprovalError(ExpenseError):
    """Raised when an approval, rejection, or payment action is not allowed."""
