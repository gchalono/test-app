"""Command-line interface."""
import argparse
import csv
import sys
from .models import format_amount, validate_amount, validate_date
from .service import ExpenseService, TrackerError
from .storage import JSONStorage, StorageError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Track expenses in a JSON file")
    parser.add_argument("--file", "--data-file", default="expenses.json", help="expense JSON file (default: expenses.json)")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="add an expense")
    add.add_argument("amount")
    add.add_argument("category")
    add.add_argument("description", nargs="?", default="")
    add.add_argument("--date", dest="expense_date")
    listing = commands.add_parser("list", help="list expenses")
    listing.add_argument("--category")
    delete = commands.add_parser("delete", help="delete an expense by ID")
    delete.add_argument("id", type=int)
    summary = commands.add_parser("summary", aliases=["monthly-summary"])
    summary.add_argument("month")
    budget = commands.add_parser("budget")
    budget_commands = budget.add_subparsers(dest="budget_command", required=True)
    set_budget = budget_commands.add_parser("set")
    set_budget.add_argument("category")
    set_budget.add_argument("amount")
    budget_commands.add_parser("list")
    delete_budget = budget_commands.add_parser("delete")
    delete_budget.add_argument("category")
    export = commands.add_parser("export")
    export.add_argument("csv_file")
    import_parser = commands.add_parser("import")
    import_parser.add_argument("csv_file")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    service = ExpenseService(JSONStorage(args.file))
    try:
        if args.command == "add":
            item = service.add(args.amount, args.category, args.description, args.expense_date)
            print(f"Added expense {item.id}: {format_amount(item.amount_cents)} [{item.category}] {item.date}")
        elif args.command == "list":
            expenses = service.list(args.category)
            if not expenses:
                print("No expenses found.")
            else:
                print("ID  DATE        AMOUNT  CATEGORY  DESCRIPTION")
                for item in expenses:
                    print(f"{item.id:<3} {item.date}  {format_amount(item.amount_cents):>6}  {item.category}  {item.description}")
        elif args.command == "delete":
            item = service.delete(args.id)
            print(f"Deleted expense {item.id}.")
        elif args.command in ("summary", "monthly-summary"):
            total, categories = service.summary(args.month)
            print(f"Total for {args.month}: {format_amount(total)}")
            budgets = service.list_budgets()
            display_categories = dict(categories)
            for category in budgets:
                display_categories.setdefault(category, 0)
            for category, amount in sorted(display_categories.items(), key=lambda pair: pair[0].casefold()):
                budget = next((value for name, value in budgets.items() if name.casefold() == category.casefold()), None)
                line = f"{category}: spent {format_amount(amount)}"
                if budget is not None:
                    delta = budget - amount
                    state = f"remaining {format_amount(delta)}" if delta >= 0 else f"overspent {format_amount(-delta)}"
                    line += f", budget {format_amount(budget)}, {state}"
                print(line)
        elif args.command == "budget":
            if args.budget_command == "set":
                service.set_budget(args.category, args.amount)
                print(f"Budget set for {args.category}.")
            elif args.budget_command == "list":
                budgets = service.list_budgets()
                for category, amount in budgets.items():
                    print(f"{category}: {format_amount(amount)}")
                if not budgets:
                    print("No budgets set.")
            else:
                service.delete_budget(args.category)
                print(f"Budget deleted for {args.category}.")
        elif args.command == "export":
            with open(args.csv_file, "w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(["id", "date", "amount", "category", "description"])
                for item in service.list():
                    writer.writerow([item.id, item.date, format_amount(item.amount_cents), item.category, item.description])
            print(f"Exported expenses to {args.csv_file}.")
        else:
            rows, errors = [], []
            try:
                with open(args.csv_file, newline="", encoding="utf-8") as stream:
                    reader = csv.DictReader(stream)
                    required = {"date", "amount", "category", "description"}
                    if reader.fieldnames is None or not required.issubset(reader.fieldnames):
                        errors.append("line 1: header must contain date, amount, category, description")
                    else:
                        for line, row in enumerate(reader, start=2):
                            try:
                                validate_date(row["date"])
                                validate_amount(row["amount"])
                                if not row["category"].strip():
                                    raise ValueError("category must not be empty")
                                if row["description"] is None:
                                    raise ValueError("description is missing")
                                rows.append((row["amount"], row["category"], row["description"], row["date"]))
                            except (ValueError, TypeError, AttributeError) as exc:
                                errors.append(f"line {line}: {exc}")
            except (OSError, UnicodeError, csv.Error) as exc:
                errors.append(f"cannot read CSV: {exc}")
            if errors:
                for error in errors:
                    print(f"Error: {error}", file=sys.stderr)
                return 1
            service.import_expenses(rows)
            print(f"Imported {len(rows)} expenses.")
        return 0
    except (TrackerError, StorageError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
