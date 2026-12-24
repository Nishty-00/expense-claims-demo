# Expense Claims Demo

A small in-memory Python application for recording, submitting, approving, and
paying employee expense claims. The package uses the standard library plus
pytest for tests.

## Requirements

- Python 3.11 or newer
- pytest (for the test suite)

## Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install pytest
```

## Run the demo

```bash
python -m expenses
```

The demo registers a few employees, creates claims, walks them through
submission and approval, and prints a short status report.

## Run tests

```bash
pytest
```

CI runs the same suite on Python 3.11 and 3.12 for every push and pull request.

## Package layout

| Module | Responsibility |
| --- | --- |
| `expenses.models` | Employee and claim dataclasses and enums |
| `expenses.errors` | Domain error types |
| `expenses.store` | In-memory store with sequential ids |
| `expenses.clock` | Clock protocol, system clock, and a fixed clock for tests |
| `expenses.employees` | Register employees and look up managers |
| `expenses.claims` | Create, submit, approve, reject, and pay claims |
| `expenses.reports` | Status listings and employee totals |
| `expenses.notifications` | Plain-text message builders |

## Claim lifecycle

1. An employee is registered with a team and optional manager.
2. A draft claim is created with a category, description, and USD amount.
3. Submitting a draft validates that the amount is positive, the category is
   known, and the description is non-empty.
4. The employee's manager may approve or reject a submitted claim.
5. An approved claim may be marked paid.

Amounts are stored as `Decimal` values in USD.
