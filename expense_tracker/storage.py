"""JSON file persistence for expenses and budgets."""
import json
import os
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable

from .models import Expense, validate_amount, validate_date


class StorageError(Exception):
    """Raised when expense data cannot be read or written safely."""


class JSONStorage:
    def __init__(self, path: str | Path = "expenses.json") -> None:
        self.path = Path(path)
        self.budgets: dict[str, int] = {}

    def load_data(self) -> tuple[list[Expense], dict[str, int]]:
        if not self.path.exists():
            self.budgets = {}
            return [], {}
        try:
            text = self.path.read_text(encoding="utf-8")
            if not text.strip():
                self.budgets = {}
                return [], {}
            data = json.loads(text)
            legacy = isinstance(data, list)
            if legacy:
                rows, budgets = data, {}
            elif isinstance(data, dict) and set(data) == {"expenses", "budgets"} and isinstance(data["expenses"], list) and isinstance(data["budgets"], dict):
                rows, budgets = data["expenses"], data["budgets"]
            else:
                raise ValueError("unknown data format; expected an expense list or expenses/budgets object")
            expenses, ids = [], set()
            for item in rows:
                if not isinstance(item, dict):
                    raise ValueError("each expense must be an object")
                legacy_keys = {"id", "amount", "category", "description", "date"}
                new_keys = {"id", "amount_cents", "category", "description", "date"}
                if set(item) == legacy_keys:
                    if not legacy:
                        raise ValueError("mixed expense amount formats")
                    raw = Decimal(str(item["amount"]))
                    if not raw.is_finite() or raw <= 0:
                        raise ValueError("legacy amount must be positive and finite")
                    cents = int((raw * 100).quantize(Decimal("1")))
                elif set(item) == new_keys:
                    if legacy:
                        raise ValueError("mixed expense amount formats")
                    cents = item["amount_cents"]
                    if isinstance(cents, bool) or not isinstance(cents, int) or cents <= 0:
                        raise ValueError("amount_cents must be a positive integer")
                else:
                    raise ValueError("expense must contain id, amount_cents, category, description, and date")
                identifier = item["id"]
                if isinstance(identifier, bool) or not isinstance(identifier, int) or identifier <= 0 or identifier in ids:
                    raise ValueError("expense IDs must be unique positive integers")
                if not isinstance(item["category"], str) or not item["category"].strip():
                    raise ValueError("expense category must not be empty")
                if not isinstance(item["description"], str):
                    raise ValueError("expense description must be a string")
                expenses.append(Expense(identifier, cents, item["category"], item["description"], validate_date(item["date"])))
                ids.add(identifier)
            normalized = {}
            for category, value in budgets.items():
                if not isinstance(category, str) or not category.strip() or isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                    raise ValueError("budgets must map non-empty categories to positive integer cents")
                key = category.casefold()
                normalized.setdefault(key, (category, value))
            self.budgets = {name: amount for name, amount in normalized.values()}
            return expenses, self.budgets.copy()
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError, TypeError, InvalidOperation) as exc:
            raise StorageError(f"cannot read expense data from '{self.path}': {exc}") from exc

    def load(self) -> list[Expense]:
        return self.load_data()[0]

    def save(self, expenses: Iterable[Expense], budgets: dict[str, int] | None = None) -> None:
        budget_values = self.budgets if budgets is None else budgets
        content = {"expenses": [expense.to_dict() for expense in expenses], "budgets": budget_values}
        temporary = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent, prefix=f".{self.path.name}.", delete=False) as stream:
                temporary = stream.name
                json.dump(content, stream, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
            temporary = None
            self.budgets = budget_values.copy()
        except (OSError, TypeError, ValueError) as exc:
            raise StorageError(f"cannot write expense data to '{self.path}': {exc}") from exc
        finally:
            if temporary is not None:
                try:
                    os.unlink(temporary)
                except OSError:
                    pass
