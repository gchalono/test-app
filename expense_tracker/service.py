"""Expense tracker business operations."""
from datetime import date
from .models import Expense, validate_amount, validate_date
from .storage import JSONStorage
class TrackerError(Exception): pass
class ValidationError(TrackerError): pass
class ExpenseNotFoundError(TrackerError): pass
class ExpenseService:
    def __init__(self, storage): self.storage=storage
    def add(self, amount, category, description="", expense_date=None):
        try:
            cents=validate_amount(amount)
            if not isinstance(category,str) or not category.strip(): raise ValueError("category must not be empty")
            if not isinstance(description,str): raise ValueError("description must be text")
            day=validate_date(expense_date if expense_date is not None else date.today().isoformat())
        except ValueError as exc: raise ValidationError(str(exc)) from exc
        expenses=self.storage.load(); spelling=next((e.category for e in expenses if e.category.casefold()==category.strip().casefold()),category.strip())
        expense=Expense(max((e.id for e in expenses),default=0)+1,cents,spelling,description,day); expenses.append(expense)
        self.storage.save(expenses); return expense
    def list(self, category=None):
        expenses=self.storage.load()
        return [e for e in expenses if category is None or e.category.casefold()==category.casefold()]
    def delete(self, identifier):
        expenses=self.storage.load(); remaining=[e for e in expenses if e.id!=identifier]
        if len(remaining)==len(expenses): raise ExpenseNotFoundError(f"expense with id {identifier} was not found")
        deleted=next(e for e in expenses if e.id==identifier); self.storage.save(remaining); return deleted
    def summary(self, month):
        if not isinstance(month,str) or len(month)!=7: raise ValidationError("month must be in YYYY-MM format")
        try:
            parsed=date.fromisoformat(month+"-01")
            if parsed.strftime("%Y-%m")!=month: raise ValueError()
        except ValueError as exc: raise ValidationError("month must be a valid month in YYYY-MM format") from exc
        totals={}; spellings={}
        for e in self.storage.load():
            if e.date[:7]==month:
                key=e.category.casefold(); spellings.setdefault(key,e.category); totals[key]=totals.get(key,0)+e.amount_cents
        categories={spellings[k]:v for k,v in totals.items()}
        return sum(totals.values()),categories
    def set_budget(self, category, amount):
        try:
            if not isinstance(category,str) or not category.strip(): raise ValueError("category must not be empty")
            cents=validate_amount(amount)
        except ValueError as exc: raise ValidationError(str(exc)) from exc
        expenses=self.storage.load(); budgets=self.storage.budgets
        name=next((e.category for e in expenses if e.category.casefold()==category.strip().casefold()),None) or next((k for k in budgets if k.casefold()==category.strip().casefold()),category.strip())
        budgets={k:v for k,v in budgets.items() if k.casefold()!=name.casefold()}; budgets[name]=cents
        self.storage.save(expenses,budgets); return name,cents
    def list_budgets(self): self.storage.load(); return dict(self.storage.budgets)
    def delete_budget(self, category):
        expenses=self.storage.load(); budgets=self.storage.budgets
        key=next((k for k in budgets if k.casefold()==category.casefold()),None)
        if key is None: raise ValidationError(f"budget for '{category}' was not found")
        del budgets[key]; self.storage.save(expenses,budgets)
