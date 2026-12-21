"""Command-line interface."""
import argparse
import sys
from .models import format_amount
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
    actions = budget.add_subparsers(dest="budget_action", required=True)
    set_command = actions.add_parser("set")
    set_command.add_argument("category")
    set_command.add_argument("amount")
    actions.add_parser("list")
    remove = actions.add_parser("delete")
    remove.add_argument("category")
    export = commands.add_parser("export")
    export.add_argument("csv_path")
    import_command = commands.add_parser("import")
    import_command.add_argument("csv_path")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    service = ExpenseService(JSONStorage(args.file))
    try:
        if args.command == "add":
            expense = service.add(args.amount, args.category, args.description, args.expense_date)
            print(f"Added expense {expense.id}: {format_amount(expense.amount_cents)} [{expense.category}] {expense.date}")
        elif args.command == "list":
            expenses = service.list(args.category)
            if not expenses:
                print("No expenses found.")
            else:
                print("ID  DATE        AMOUNT  CATEGORY  DESCRIPTION")
                for item in expenses:
                    print(f"{item.id:<3} {item.date}  {format_amount(item.amount_cents):>6}  {item.category}  {item.description}")
        elif args.command == "delete":
            print(f"Deleted expense {service.delete(args.id).id}.")
        elif args.command in ("summary", "monthly-summary"):
            total, categories = service.summary(args.month)
            print(f"Total for {args.month}: {format_amount(total)}")
            budgets = service.budgets()
            for category, amount in sorted(categories.items(), key=lambda pair: pair[0].casefold()):
                line = f"{category}: spent {format_amount(amount)}"
                budget = budgets.get(category.casefold())
                if budget:
                    difference = budget[1] - amount
                    state = f"remaining {format_amount(difference)}" if difference >= 0 else f"overspent {format_amount(-difference)}"
                    line += f", budget {format_amount(budget[1])}, {state}"
                print(line)
        elif args.command == "budget":
            if args.budget_action == "set":
                service.set_budget(args.category, args.amount)
            elif args.budget_action == "delete":
                service.delete_budget(args.category)
            else:
                for category, cents in sorted(service.budgets().values()):
                    print(f"{category}: {format_amount(cents)}")
        elif args.command == "export":
            service.export_csv(args.csv_path)
        else:
            service.import_csv(args.csv_path)
        return 0
    except (TrackerError, StorageError, OSError, UnicodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
