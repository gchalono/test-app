import json
import tempfile
import unittest
from pathlib import Path
from expense_tracker.database import Database
from expense_tracker.models import Expense


class DatabaseTests(unittest.TestCase):
    def test_persistence_category_spelling_and_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(Path(tmp) / 'data.sqlite')
            first = db.save_expense(Expense(0, 125, 'Food', 'lunch', '2024-01-02'))
            second = db.save_expense(Expense(0, 200, 'FOOD', 'tea', '2024-01-03'))
            self.assertEqual(first.category, second.category)
            self.assertEqual(len(Database(db.path).expenses()), 2)
            source = Path(tmp) / 'legacy.json'
            source.write_text(json.dumps([{'id':4,'amount':1.23,'category':'Coffee','description':'cup','date':'2024-01-01'}]))
            self.assertEqual(db.import_json(source), 1)
            self.assertEqual(db.expenses()[0].amount_cents, 123)

    def test_current_json_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'x.json'
            source.write_text(json.dumps({'expenses':[{'id':1,'amount_cents':500,'category':'A','description':'x','date':'2024-01-01'}], 'budgets':{'A':{'category':'A','amount_cents':1000}}}))
            db=Database(Path(tmp)/'db.sqlite'); db.import_json(source)
            with db.connect() as conn: self.assertEqual(conn.execute('select amount_cents from budgets').fetchone()[0],1000)
