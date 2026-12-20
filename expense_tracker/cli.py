"""Command-line interface."""
import argparse
import sys
from .service import ExpenseService, TrackerError
from .storage import JSONStorage, StorageError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Track expenses in a JSON file")
    parser.add_argument("--file", "--data-file", default="expenses.json", help="expense JSON file (default: expenses.json)")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="add an expense")
    add.add_argument("amount", help="positive amount")
    add.add_argument("category", help="expense category")
    add.add_argument("description", nargs="?", default="", help="optional description")
    add.add_argument("--date", dest="expense_date", help="date in YYYY-MM-DD format (default: today)")
    listing = commands.add_parser("list", help="list expenses")
    listing.add_argument("--category", help="show only this category")
    delete = commands.add_parser("delete", help="delete an expense by ID")
    delete.add_argument("id", type=int)
    summary = commands.add_parser("summary", aliases=["monthly-summary"], help="show totals for a month")
    summary.add_argument("month", help="month in YYYY-MM format")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    service = ExpenseService(JSONStorage(args.file))
    try:
        if args.command == "add":
            expense = service.add(args.amount, args.category, args.description, args.expense_date)
            print(f"Added expense {expense.id}: {expense.amount:g} [{expense.category}] {expense.date}")
        elif args.command == "list":
            expenses = service.list(args.category)
            if not expenses:
                print("No expenses found.")
            else:
                print("ID  DATE        AMOUNT  CATEGORY  DESCRIPTION")
                for item in expenses:
                    print(f"{item.id:<3} {item.date}  {item.amount:>6g}  {item.category}  {item.description}")
        elif args.command == "delete":
            expense = service.delete(args.id)
            print(f"Deleted expense {expense.id}.")
        else:
            total, categories = service.summary(args.month)
            print(f"Total for {args.month}: {total:.2f}")
            for category, amount in sorted(categories.items(), key=lambda pair: pair[0].casefold()):
                print(f"{category}: {amount:.2f}")
        return 0
    except (TrackerError, StorageError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
