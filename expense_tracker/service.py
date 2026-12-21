"""Expense tracker business operations."""
import csv
from datetime import date
from .models import Expense, validate_amount, validate_date
from .storage import JSONStorage


class TrackerError(Exception):
    """Base error for user-correctable tracker failures."""


class ValidationError(TrackerError):
    pass


class ExpenseNotFoundError(TrackerError):
    pass


class ImportValidationError(ValidationError):
    def __init__(self, errors):
        self.errors = errors
        super().__init__("CSV import failed: " + "; ".join(f"line {line}: {reason}" for line, reason in errors))


class ExpenseService:
    def __init__(self, storage: JSONStorage) -> None:
        self.storage = storage

    def add(self, amount, category: str, description: str = "", expense_date: str | None = None) -> Expense:
        try:
            cents = validate_amount(amount)
            if not isinstance(category, str) or not category.strip():
                raise ValueError("category must not be empty")
            if not isinstance(description, str):
                raise ValueError("description must be text")
            expense_date = validate_date(expense_date if expense_date is not None else date.today().isoformat())
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        expenses = self.storage.load()
        category = self._spelling(expenses, category.strip())
        expense = Expense(max((item.id for item in expenses), default=0) + 1, cents, category, description, expense_date)
        expenses.append(expense)
        self.storage.save(expenses)
        return expense

    def _spelling(self, expenses, category):
        key = category.casefold()
        expense_match = next((item.category for item in expenses if item.category.casefold() == key), None)
        if expense_match is not None:
            return expense_match
        budget_match = self.storage.budgets.get(key)
        return budget_match[0] if budget_match is not None else category

    def list(self, category: str | None = None) -> list[Expense]:
        expenses = self.storage.load()
        return [item for item in expenses if category is None or item.category.casefold() == category.casefold()]

    def delete(self, identifier: int) -> Expense:
        expenses = self.storage.load()
        remaining = [item for item in expenses if item.id != identifier]
        if len(remaining) == len(expenses):
            raise ExpenseNotFoundError(f"expense with id {identifier} was not found")
        deleted = next(item for item in expenses if item.id == identifier)
        self.storage.save(remaining)
        return deleted

    def summary(self, month: str):
        if not isinstance(month, str) or len(month) != 7:
            raise ValidationError("month must be in YYYY-MM format")
        try:
            parsed = date.fromisoformat(month + "-01")
            if parsed.strftime("%Y-%m") != month:
                raise ValueError()
        except ValueError as exc:
            raise ValidationError("month must be a valid month in YYYY-MM format") from exc
        totals = {}
        expenses = self.storage.load()
        for expense in expenses:
            if expense.date[:7] == month:
                category = self._spelling(expenses, expense.category)
                totals[category] = totals.get(category, 0) + expense.amount_cents
        for spelling, _ in self.storage.budgets.values():
            totals.setdefault(spelling, 0)
        return sum(totals.values()), totals

    def set_budget(self, category, amount):
        try:
            cents = validate_amount(amount)
            if not isinstance(category, str) or not category.strip():
                raise ValueError("category must not be empty")
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        expenses = self.storage.load()
        key = category.strip().casefold()
        old = self.storage.budgets.get(key)
        spelling = old[0] if old else self._spelling(expenses, category.strip())
        self.storage.budgets[key] = (spelling, cents)
        self.storage.save(expenses)

    def budgets(self):
        self.storage.load()
        return dict(self.storage.budgets)

    def delete_budget(self, category):
        expenses = self.storage.load()
        if self.storage.budgets.pop(category.casefold(), None) is None:
            raise ValidationError(f"budget for '{category}' was not found")
        self.storage.save(expenses)

    def export_csv(self, path):
        with open(path, "w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["id", "date", "amount", "category", "description"])
            for e in self.storage.load():
                writer.writerow([e.id, e.date, f"{e.amount_cents // 100}.{e.amount_cents % 100:02d}", e.category, e.description])

    def import_csv(self, path):
        expenses = self.storage.load()
        rows, errors = [], []
        with open(path, newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != ["id", "date", "amount", "category", "description"]:
                raise ImportValidationError([(1, "expected header id,date,amount,category,description")])
            for line, row in enumerate(reader, 2):
                try:
                    if None in row or any(row.get(field) is None for field in ("date", "amount", "category", "description")):
                        raise ValueError("row has missing or extra columns")
                    category = row["category"]
                    if category is None or not category.strip():
                        raise ValueError("category must not be empty")
                    if row["description"] is None:
                        raise ValueError("description is required")
                    record = Expense(1, validate_amount(row["amount"]), category.strip(), row["description"], validate_date(row["date"]))
                    rows.append(record)
                except (ValueError, TypeError, KeyError) as exc:
                    errors.append((line, str(exc) or "invalid row"))
        if errors:
            raise ImportValidationError(errors)
        for row in rows:
            category = self._spelling(expenses, row.category)
            expenses.append(Expense(max((e.id for e in expenses), default=0) + 1, row.amount_cents, category, row.description, row.date))
        self.storage.save(expenses)
