"""SQLite persistence for the web application."""
import sqlite3
from pathlib import Path
from .models import Expense


class Database:
    def __init__(self, path="expenses.sqlite3"):
        self.path = str(path)
        self.initialize()

    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    def initialize(self):
        with self.connect() as db:
            db.executescript('''CREATE TABLE IF NOT EXISTS expenses (id INTEGER PRIMARY KEY, amount_cents INTEGER NOT NULL CHECK(amount_cents > 0), category TEXT NOT NULL COLLATE NOCASE, description TEXT NOT NULL, date TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS budgets (category TEXT PRIMARY KEY COLLATE NOCASE, amount_cents INTEGER NOT NULL CHECK(amount_cents > 0));''')

    def expenses(self):
        with self.connect() as db:
            return [Expense(r['id'], r['amount_cents'], r['category'], r['description'], r['date']) for r in db.execute('SELECT * FROM expenses ORDER BY date DESC, id DESC')]

    def save_expense(self, expense, identifier=None):
        with self.connect() as db:
            match = db.execute('SELECT category FROM expenses WHERE category=? LIMIT 1', (expense.category,)).fetchone()
            if not match:
                match = db.execute('SELECT category FROM budgets WHERE category=?', (expense.category,)).fetchone()
            category = match['category'] if match else expense.category.strip()
            if identifier is None:
                cur = db.execute('INSERT INTO expenses(amount_cents,category,description,date) VALUES(?,?,?,?)', (expense.amount_cents, category, expense.description, expense.date))
                identifier = cur.lastrowid
            else:
                db.execute('INSERT INTO expenses(id,amount_cents,category,description,date) VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET amount_cents=excluded.amount_cents,category=excluded.category,description=excluded.description,date=excluded.date', (identifier, expense.amount_cents, category, expense.description, expense.date))
            return Expense(identifier, expense.amount_cents, category, expense.description, expense.date)

    def import_json(self, path):
        from .storage import JSONStorage
        storage = JSONStorage(path)
        expenses = storage.load()
        with self.connect() as db:
            db.execute('DELETE FROM expenses')
            db.execute('DELETE FROM budgets')
            for e in expenses:
                db.execute('INSERT INTO expenses VALUES(?,?,?,?,?)', (e.id,e.amount_cents,e.category,e.description,e.date))
            for name, cents in storage.budgets.values():
                db.execute('INSERT INTO budgets VALUES(?,?)', (name,cents))
        return len(expenses)

    def set_budget(self, category, cents):
        with self.connect() as db:
            row = db.execute('SELECT category FROM expenses WHERE category=? UNION SELECT category FROM budgets WHERE category=? LIMIT 1', (category,category)).fetchone()
            name = row['category'] if row else category.strip()
            db.execute('INSERT INTO budgets VALUES(?,?) ON CONFLICT(category) DO UPDATE SET amount_cents=excluded.amount_cents', (name,cents))
            return name
