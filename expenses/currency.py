"""Currency conversion into the application's USD base currency."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from expenses.errors import InvalidClaimError

BASE_CURRENCY = "USD"
_TWOPLACES = Decimal("0.01")

# Configured spot rates expressed as units of USD per one unit of currency.
EXCHANGE_RATES: dict[str, Decimal] = {
    "USD": Decimal("1"),
    "EUR": Decimal("1.08"),
    "GBP": Decimal("1.27"),
    "INR": Decimal("0.012"),
}


def normalize_currency(currency: str) -> str:
    """Return an uppercase currency code or raise if it is not configured."""
    if currency is None:
        raise InvalidClaimError("Currency is required.")
    code = str(currency).strip().upper()
    if code not in EXCHANGE_RATES:
        allowed = ", ".join(sorted(EXCHANGE_RATES))
        raise InvalidClaimError(
            f"Unsupported currency {currency!r}. Expected one of: {allowed}."
        )
    return code


def convert_to_base(amount: Decimal | str | int | float, currency: str) -> Decimal:
    """Convert ``amount`` in ``currency`` to USD.

    The result is rounded half up to two decimal places.
    """
    code = normalize_currency(currency)
    try:
        parsed = Decimal(str(amount))
    except (InvalidOperation, ValueError) as exc:
        raise InvalidClaimError("Claim amount must be a valid number.") from exc
    if not parsed.is_finite():
        raise InvalidClaimError("Claim amount must be a valid number.")
    converted = parsed * EXCHANGE_RATES[code]
    return converted.quantize(_TWOPLACES, rounding=ROUND_HALF_UP)
