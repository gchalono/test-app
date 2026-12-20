"""Expense data model and validation."""
from dataclasses import dataclass, asdict
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

@dataclass(frozen=True)
class Expense:
    id: int
    amount_cents: int
    category: str
    description: str
    date: str
    def to_dict(self): return asdict(self)

def validate_date(value: str) -> str:
    if not isinstance(value, str): raise ValueError("date must be in YYYY-MM-DD format")
    try: parsed = date.fromisoformat(value)
    except ValueError as exc: raise ValueError("date must be a valid date in YYYY-MM-DD format") from exc
    if parsed.isoformat() != value: raise ValueError("date must be in YYYY-MM-DD format")
    return value

def validate_amount(value: Any) -> int:
    if isinstance(value, bool): raise ValueError("amount must be a positive number with at most two decimal places")
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or amount <= 0 or amount.as_tuple().exponent < -2: raise ValueError()
        cents = amount * 100
        if cents != cents.to_integral_value(): raise ValueError()
        return int(cents)
    except (InvalidOperation, ValueError, TypeError, OverflowError) as exc:
        raise ValueError("amount must be a positive number with at most two decimal places") from exc

def format_amount(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"
