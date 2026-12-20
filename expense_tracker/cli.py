"""Command-line interface."""
import argparse, csv, sys
from .service import ExpenseService, TrackerError
from .storage import JSONStorage, StorageError
from .models import validate_amount, validate_date, format_amount, Expense

def build_parser():
    parser=argparse.ArgumentParser(description="Track expenses in a JSON file"); parser.add_argument("--file","--data-file",default="expenses.json")
    commands=parser.add_subparsers(dest="command",required=True)
    add=commands.add_parser("add"); add.add_argument("amount"); add.add_argument("category"); add.add_argument("description",nargs="?",default=""); add.add_argument("--date",dest="expense_date")
    listing=commands.add_parser("list"); listing.add_argument("--category")
    delete=commands.add_parser("delete"); delete.add_argument("id",type=int)
    summary=commands.add_parser("summary",aliases=["monthly-summary"]); summary.add_argument("month")
    budget=commands.add_parser("budget"); subs=budget.add_subparsers(dest="budget_command",required=True)
    b=subs.add_parser("set"); b.add_argument("category"); b.add_argument("amount")
    subs.add_parser("list"); b=subs.add_parser("delete"); b.add_argument("category")
    ex=commands.add_parser("export"); ex.add_argument("csv_path")
    im=commands.add_parser("import"); im.add_argument("csv_path")
    return parser

def main(argv=None):
    args=build_parser().parse_args(argv); storage=JSONStorage(args.file if getattr(args,"command",None) else "expenses.json"); service=ExpenseService(storage)
    try:
        if args.command=="add":
            e=service.add(args.amount,args.category,args.description,args.expense_date); print(f"Added expense {e.id}: {format_amount(e.amount_cents)} [{e.category}] {e.date}")
        elif args.command=="list":
            items=service.list(args.category)
            if not items: print("No expenses found.")
            else:
                print("ID  DATE        AMOUNT  CATEGORY  DESCRIPTION")
                for e in items: print(f"{e.id:<3} {e.date}  {format_amount(e.amount_cents):>6}  {e.category}  {e.description}")
        elif args.command=="delete": service.delete(args.id); print(f"Deleted expense {args.id}.")
        elif args.command in ("summary","monthly-summary"):
            total,categories=service.summary(args.month); print(f"Total for {args.month}: {format_amount(total)}")
            budgets=service.list_budgets(); bycase={k.casefold():v for k,v in budgets.items()}
            for category,cents in sorted(categories.items(),key=lambda p:p[0].casefold()):
                budget=bycase.get(category.casefold()); suffix=""
                if budget is not None: suffix=f" (budget {format_amount(budget)}, " + (f"remaining {format_amount(budget-cents)}" if budget>=cents else f"overspent {format_amount(cents-budget)}")+")"
                print(f"{category}: {format_amount(cents)}{suffix}")
            for category,budget in budgets.items():
                if category.casefold() not in {k.casefold() for k in categories}: print(f"{category}: 0.00 (budget {format_amount(budget)}, remaining {format_amount(budget)})")
        elif args.command=="budget":
            if args.budget_command=="set":
                name,cents=service.set_budget(args.category,args.amount); print(f"Budget set: {name} {format_amount(cents)}")
            elif args.budget_command=="list":
                for name,cents in service.list_budgets().items(): print(f"{name}: {format_amount(cents)}")
            else: service.delete_budget(args.category); print("Budget deleted.")
        elif args.command=="export":
            with open(args.csv_path,"w",newline="",encoding="utf-8") as f:
                writer=csv.writer(f); writer.writerow(["id","date","amount","category","description"])
                for e in service.list(): writer.writerow([e.id,e.date,format_amount(e.amount_cents),e.category,e.description])
        else:
            errors=[]; imported=[]
            try:
                with open(args.csv_path,newline="",encoding="utf-8") as f:
                    reader=csv.DictReader(f)
                    if reader.fieldnames is None or not {"date","amount","category","description"}.issubset(reader.fieldnames): raise ValueError("CSV header must contain date, amount, category, description")
                    for row in reader:
                        line=reader.line_num
                        try:
                            if None in row:
                                raise ValueError("row has more fields than the CSV header")
                            cents=validate_amount(row["amount"]); day=validate_date(row["date"])
                            if not row["category"].strip(): raise ValueError("category must not be empty")
                            if row["description"] is None: raise ValueError("description must be text")
                            imported.append((cents,row["category"],row["description"],day))
                        except (ValueError,AttributeError,TypeError) as exc: errors.append(f"line {line}: {exc}")
            except (OSError,UnicodeError,csv.Error,ValueError) as exc: errors.append(f"line 1: {exc}")
            if errors:
                for err in errors: print(f"Error: {err}",file=sys.stderr)
                return 1
            expenses=storage.load(); nextid=max((e.id for e in expenses),default=0)+1
            for cents,category,description,day in imported:
                spell=next((e.category for e in expenses if e.category.casefold()==category.casefold()),category)
                expenses.append(Expense(nextid,cents,spell,description,day)); nextid+=1
            storage.save(expenses); print(f"Imported {len(imported)} expenses.")
        return 0
    except (TrackerError,StorageError,OSError) as exc:
        print(f"Error: {exc}",file=sys.stderr); return 1
