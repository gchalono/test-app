"""Expense tracker business operations."""
from datetime import date
from .models import Expense, validate_amount, validate_date
from .storage import JSONStorage


class TrackerError(Exception):
    """Base error for user-correctable tracker failures."""


class ValidationError(TrackerError):
    pass


class ExpenseNotFoundError(TrackerError):
    pass


class ExpenseService:
    def __init__(self, storage: JSONStorage) -> None:
        self.storage = storage

    def add(self, amount, category: str, description: str = "", expense_date: str | None = None) -> Expense:
        try:
            amount = validate_amount(amount)
            if not isinstance(category, str) or not category.strip():
                raise ValueError("category must not be empty")
            if not isinstance(description, str):
                raise ValueError("description must be text")
            expense_date = validate_date(expense_date if expense_date is not None else date.today().isoformat())
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        expenses = self.storage.load()
        expense = Expense(max((item.id for item in expenses), default=0) + 1, amount, category.strip(), description, expense_date)
        expenses.append(expense)
        self.storage.save(expenses)
        return expense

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

    def summary(self, month: str) -> tuple[float, dict[str, float]]:
        if not isinstance(month, str) or len(month) != 7:
            raise ValidationError("month must be in YYYY-MM format")
        try:
            parsed = date.fromisoformat(month + "-01")
            if parsed.strftime("%Y-%m") != month:
                raise ValueError()
        except ValueError as exc:
            raise ValidationError("month must be a valid month in YYYY-MM format") from exc
        totals: dict[str, float] = {}
        for expense in self.storage.load():
            if expense.date[:7] == month:
                totals[expense.category] = totals.get(expense.category, 0.0) + expense.amount
        return sum(totals.values()), totals
