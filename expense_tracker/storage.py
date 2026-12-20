"""JSON file persistence for expenses."""
import json, os, tempfile
from pathlib import Path
from typing import Iterable
from decimal import Decimal, InvalidOperation
from .models import Expense, validate_amount, validate_date

class StorageError(Exception):
    """Raised when expense data cannot be read or written safely."""

class JSONStorage:
    def __init__(self, path="expenses.json"):
        self.path = Path(path); self.budgets = {}
    def load(self):
        self.budgets = {}
        if not self.path.exists(): return []
        try:
            text=self.path.read_text(encoding="utf-8")
            if not text.strip(): return []
            data=json.loads(text)
            if isinstance(data,list): entries=data
            elif isinstance(data,dict) and set(data) <= {"expenses","budgets"} and "expenses" in data:
                entries=data["expenses"]; self.budgets=data.get("budgets",{})
                if not isinstance(self.budgets,dict): raise ValueError("budgets must be an object")
            else: raise ValueError("top-level JSON must be an expense list or object with expenses and budgets")
            if not isinstance(entries,list): raise ValueError("expenses must be a list")
            results=[]; ids=set(); format_seen=None
            for item in entries:
                if not isinstance(item,dict): raise ValueError("each expense must be an object")
                fields=set(item)
                fmt = "legacy" if fields == {"id","amount","category","description","date"} else "cents" if fields == {"id","amount_cents","category","description","date"} else None
                if fmt is None: raise ValueError("expense has unknown fields or missing required fields")
                if format_seen and format_seen != fmt: raise ValueError("mixed legacy amount and amount_cents formats are not supported")
                format_seen=fmt
                ident=item["id"]
                if isinstance(ident,bool) or not isinstance(ident,int) or ident<=0 or ident in ids: raise ValueError("expense IDs must be unique positive integers")
                category=item["category"]
                if not isinstance(category,str) or not category.strip(): raise ValueError("expense category must not be empty")
                if not isinstance(item["description"],str): raise ValueError("expense description must be a string")
                if fmt == "legacy":
                    amount=Decimal(str(item["amount"]))
                    if not amount.is_finite() or amount<=0: raise ValueError("invalid legacy amount")
                    cents=int((amount*100).quantize(Decimal("1")))
                else:
                    cents=item["amount_cents"]
                    if isinstance(cents,bool) or not isinstance(cents,int) or cents<=0: raise ValueError("amount_cents must be a positive integer")
                results.append(Expense(ident,cents,category,item["description"],validate_date(item["date"]))); ids.add(ident)
            for key,value in self.budgets.items():
                if not isinstance(key,str) or isinstance(value,bool) or not isinstance(value,int) or value<=0: raise ValueError("invalid budget data")
            return results
        except (OSError,UnicodeError,json.JSONDecodeError,ValueError,TypeError,InvalidOperation) as exc: raise StorageError(f"cannot read expense data from '{self.path}': {exc}") from exc
    def save(self, expenses: Iterable[Expense], budgets=None):
        if budgets is not None: self.budgets=budgets
        payload={"expenses":[e.to_dict() for e in expenses],"budgets":self.budgets}
        temp=None
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=self.path.parent,delete=False) as stream:
                temp=stream.name; json.dump(payload,stream,indent=2); stream.write("\n"); stream.flush(); os.fsync(stream.fileno())
            os.replace(temp,self.path); temp=None
        except (OSError,TypeError,ValueError) as exc: raise StorageError(f"cannot write expense data to '{self.path}': {exc}") from exc
        finally:
            if temp:
                try: os.unlink(temp)
                except OSError: pass
