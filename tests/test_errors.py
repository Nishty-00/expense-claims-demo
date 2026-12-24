"""Tests for the error hierarchy."""

from __future__ import annotations

from expenses.errors import (
    ApprovalError,
    ExpenseError,
    InvalidClaimError,
    NotFoundError,
)


def test_domain_errors_inherit_from_expense_error() -> None:
    assert issubclass(NotFoundError, ExpenseError)
    assert issubclass(InvalidClaimError, ExpenseError)
    assert issubclass(ApprovalError, ExpenseError)


def test_errors_preserve_message() -> None:
    err = NotFoundError("missing")
    assert str(err) == "missing"
    assert isinstance(InvalidClaimError("bad"), ExpenseError)
    assert isinstance(ApprovalError("nope"), ExpenseError)
