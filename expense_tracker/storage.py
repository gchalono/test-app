"""JSON file persistence for expenses."""
import json
import os
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import tempfile
from pathlib import Path
from typing import Iterable

from .models import Expense, validate_amount, validate_date


class StorageError(Exception):
    """Raised when expense data cannot be read or written safely."""


class JSONStorage:
    def __init__(self, path: str | Path = "expenses.json") -> None:
        self.path = Path(path)
        self.budgets: dict[str, tuple[str, int]] = {}

    def load(self) -> list[Expense]:
        self.budgets = {}
        if not self.path.exists():
            return []
        try:
            text = self.path.read_text(encoding="utf-8")
            if not text.strip():
                return []
            data = json.loads(text)
            legacy = isinstance(data, list)
            if legacy:
                entries, raw_budgets = data, {}
            elif isinstance(data, dict) and set(data) == {"expenses", "budgets"} and isinstance(data["expenses"], list) and isinstance(data["budgets"], dict):
                entries, raw_budgets = data["expenses"], data["budgets"]
            else:
                raise ValueError("unknown data format; expected legacy expense list or expenses/budgets object")
            expenses, ids = [], set()
            spellings = {}
            formats = set()
            for item in entries:
                if not isinstance(item, dict):
                    raise ValueError("each expense must be an object")
                old = set(item) == {"id", "amount", "category", "description", "date"}
                new = set(item) == {"id", "amount_cents", "category", "description", "date"}
                if old == new:
                    raise ValueError("mixed or unknown expense format")
                formats.add("legacy" if old else "cents")
                if len(formats) > 1:
                    raise ValueError("mixed or unknown expense formats")
                identifier = item["id"]
                if isinstance(identifier, bool) or not isinstance(identifier, int) or identifier <= 0 or identifier in ids:
                    raise ValueError("expense IDs must be unique positive integers")
                if not isinstance(item["category"], str) or not item["category"].strip() or not isinstance(item["description"], str):
                    raise ValueError("invalid expense category or description")
                if old:
                    try:
                        legacy_amount = Decimal(str(item["amount"]))
                        if not legacy_amount.is_finite() or legacy_amount <= 0:
                            raise ValueError("legacy amount must be a positive number")
                        cents = int((legacy_amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
                    except (InvalidOperation, TypeError) as exc:
                        raise ValueError("invalid legacy amount") from exc
                else:
                    cents = item["amount_cents"]
                if isinstance(cents, bool) or not isinstance(cents, int) or cents <= 0:
                    raise ValueError("amount_cents must be a positive integer")
                category = item["category"].strip()
                key = category.casefold()
                category = spellings.setdefault(key, category)
                expenses.append(Expense(identifier, cents, category, item["description"], validate_date(item["date"])))
                ids.add(identifier)
            for key, value in raw_budgets.items():
                if not isinstance(key, str) or not key.strip():
                    raise ValueError("invalid budget category")
                cents = value.get("amount_cents") if isinstance(value, dict) else value
                if isinstance(cents, bool) or not isinstance(cents, int) or cents <= 0:
                    raise ValueError("budget amount_cents must be a positive integer")
                stored_spelling = value.get("category", key) if isinstance(value, dict) else key
                if not isinstance(stored_spelling, str) or not stored_spelling.strip():
                    raise ValueError("invalid budget category spelling")
                spelling = spellings.setdefault(key.casefold(), stored_spelling.strip())
                self.budgets[key.casefold()] = (spelling, cents)
            return expenses
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError, TypeError) as exc:
            raise StorageError(f"cannot read expense data from '{self.path}': {exc}") from exc

    def save(self, expenses: Iterable[Expense]) -> None:
        temporary = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            payload = {"expenses": [expense.to_dict() for expense in expenses],
                      "budgets": {key: {"category": name, "amount_cents": cents} for key, (name, cents) in self.budgets.items()}}
            fd, temporary = tempfile.mkstemp(dir=self.path.parent, prefix=f".{self.path.name}.")
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                stream.write(json.dumps(payload, indent=2) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        except (OSError, TypeError, ValueError) as exc:
            if temporary:
                try:
                    os.unlink(temporary)
                except OSError:
                    pass
            raise StorageError(f"cannot write expense data to '{self.path}': {exc}") from exc
