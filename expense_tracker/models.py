"""Expense data model and date/amount validation."""
from dataclasses import dataclass, asdict
from datetime import date
from math import isfinite
from typing import Any


@dataclass(frozen=True)
class Expense:
    id: int
    amount: float
    category: str
    description: str
    date: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def validate_date(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("date must be in YYYY-MM-DD format")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("date must be a valid date in YYYY-MM-DD format") from exc
    if parsed.isoformat() != value:
        raise ValueError("date must be in YYYY-MM-DD format")
    return value


def validate_amount(value: Any) -> float:
    if isinstance(value, bool):
        raise ValueError("amount must be a positive number")
    try:
        amount = float(value)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError("amount must be a positive number") from exc
    if not isfinite(amount) or amount <= 0:
        raise ValueError("amount must be a positive number")
    return amount
