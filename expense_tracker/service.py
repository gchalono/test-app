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
            cents = validate_amount(amount)
            if not isinstance(category, str) or not category.strip():
                raise ValueError("category must not be empty")
            if not isinstance(description, str):
                raise ValueError("description must be text")
            expense_date = validate_date(expense_date if expense_date is not None else date.today().isoformat())
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        expenses, budgets = self.storage.load_data()
        expense = Expense(max((item.id for item in expenses), default=0) + 1, cents, self._category_name(category.strip(), expenses, budgets), description, expense_date)
        expenses.append(expense)
        self.storage.save(expenses, budgets)
        return expense

    @staticmethod
    def _category_name(category, expenses, budgets):
        key = category.casefold()
        for item in expenses:
            if item.category.casefold() == key:
                return item.category
        for name in budgets:
            if name.casefold() == key:
                return name
        return category

    def list(self, category: str | None = None) -> list[Expense]:
        expenses = self.storage.load()
        return [item for item in expenses if category is None or item.category.casefold() == category.casefold()]

    def delete(self, identifier: int) -> Expense:
        expenses, budgets = self.storage.load_data()
        remaining = [item for item in expenses if item.id != identifier]
        if len(remaining) == len(expenses):
            raise ExpenseNotFoundError(f"expense with id {identifier} was not found")
        deleted = next(item for item in expenses if item.id == identifier)
        self.storage.save(remaining, budgets)
        return deleted

    def set_budget(self, category: str, amount) -> None:
        try:
            cents = validate_amount(amount)
            if not category.strip():
                raise ValueError("category must not be empty")
        except (ValueError, AttributeError) as exc:
            raise ValidationError(str(exc)) from exc
        expenses, budgets = self.storage.load_data()
        name = self._category_name(category.strip(), expenses, budgets)
        budgets[name] = cents
        self.storage.save(expenses, budgets)

    def list_budgets(self):
        return self.storage.load_data()[1]

    def delete_budget(self, category: str) -> None:
        expenses, budgets = self.storage.load_data()
        found = next((name for name in budgets if name.casefold() == category.casefold()), None)
        if found is None:
            raise ValidationError(f"budget for {category} was not found")
        del budgets[found]
        self.storage.save(expenses, budgets)

    def import_expenses(self, expenses):
        current, budgets = self.storage.load_data()
        for amount, category, description, day in expenses:
            try:
                cents = validate_amount(amount)
                if not category.strip() or not isinstance(description, str):
                    raise ValueError("category and description must be text")
                day = validate_date(day)
            except (ValueError, AttributeError) as exc:
                raise ValidationError(str(exc)) from exc
            current.append(Expense(max((item.id for item in current), default=0) + 1, cents, self._category_name(category.strip(), current, budgets), description, day))
        self.storage.save(current, budgets)

    def summary(self, month: str) -> tuple[int, dict[str, int]]:
        if not isinstance(month, str) or len(month) != 7:
            raise ValidationError("month must be in YYYY-MM format")
        try:
            parsed = date.fromisoformat(month + "-01")
            if parsed.strftime("%Y-%m") != month:
                raise ValueError()
        except ValueError as exc:
            raise ValidationError("month must be a valid month in YYYY-MM format") from exc
        totals = {}
        for expense in self.storage.load():
            if expense.date[:7] == month:
                key = next((name for name in totals if name.casefold() == expense.category.casefold()), expense.category)
                totals[key] = totals.get(key, 0) + expense.amount_cents
        return sum(totals.values()), totals
