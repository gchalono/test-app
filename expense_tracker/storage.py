"""JSON file persistence for expenses."""
import json
from pathlib import Path
from typing import Iterable

from .models import Expense, validate_amount, validate_date


class StorageError(Exception):
    """Raised when expense data cannot be read or written safely."""


class JSONStorage:
    def __init__(self, path: str | Path = "expenses.json") -> None:
        self.path = Path(path)

    def load(self) -> list[Expense]:
        if not self.path.exists():
            return []
        try:
            text = self.path.read_text(encoding="utf-8")
            if not text.strip():
                return []
            data = json.loads(text)
            if not isinstance(data, list):
                raise ValueError("top-level JSON value must be a list")
            expenses = []
            ids = set()
            for item in data:
                if not isinstance(item, dict) or set(item) != {"id", "amount", "category", "description", "date"}:
                    raise ValueError("each expense must contain id, amount, category, description, and date")
                identifier = item["id"]
                if isinstance(identifier, bool) or not isinstance(identifier, int) or identifier <= 0 or identifier in ids:
                    raise ValueError("expense IDs must be unique positive integers")
                if not isinstance(item["category"], str) or not item["category"].strip():
                    raise ValueError("expense category must not be empty")
                if not isinstance(item["description"], str):
                    raise ValueError("expense description must be a string")
                expenses.append(Expense(identifier, validate_amount(item["amount"]), item["category"], item["description"], validate_date(item["date"])))
                ids.add(identifier)
            return expenses
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError, TypeError) as exc:
            raise StorageError(f"cannot read expense data from '{self.path}': {exc}") from exc

    def save(self, expenses: Iterable[Expense]) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps([expense.to_dict() for expense in expenses], indent=2) + "\n", encoding="utf-8")
        except (OSError, TypeError, ValueError) as exc:
            raise StorageError(f"cannot write expense data to '{self.path}': {exc}") from exc
