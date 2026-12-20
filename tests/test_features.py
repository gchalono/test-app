import csv, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from expense_tracker.models import validate_amount, format_amount
from expense_tracker.storage import JSONStorage, StorageError
from expense_tracker.service import ExpenseService
from expense_tracker.cli import main

class FeatureTests(unittest.TestCase):
 def test_money(self):
  self.assertEqual(validate_amount('0.1'),10); self.assertEqual(validate_amount('19.99'),1999); self.assertEqual(format_amount(1200),'12.00')
  for val in ('1.001','NaN','Infinity','0','-2','abc'):
   with self.assertRaises(ValueError): validate_amount(val)
 def test_legacy_and_mixed(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'x'; p.write_text('[{"id":1,"amount":19.99,"category":"A","description":"","date":"2024-01-01"}]')
   s=JSONStorage(p); self.assertEqual(s.load()[0].amount_cents,1999); s.save(s.load()); self.assertIn('amount_cents',p.read_text())
   p.write_text('[{"id":1,"amount":1,"category":"A","description":"","date":"2024-01-01"},{"id":2,"amount_cents":100,"category":"B","description":"","date":"2024-01-01"}]')
   with self.assertRaises(StorageError): s.load()
 def test_case_budget_csv_atomic(self):
  with tempfile.TemporaryDirectory() as d:
   path=Path(d)/'data'; svc=ExpenseService(JSONStorage(path)); svc.add('12.50','Food',expense_date='2024-01-01'); svc.add('1','FOOD',expense_date='2024-01-02')
   self.assertEqual([e.category for e in svc.list('fOoD')],['Food','Food']); svc.set_budget('food','20')
   self.assertEqual(svc.summary('2024-01'),(1350,{'Food':1350})); self.assertEqual(svc.list_budgets(),{'Food':2000})
   csvpath=Path(d)/'x.csv'; self.assertEqual(main(['--file',str(path),'export',str(csvpath)]),0)
   self.assertEqual(main(['--file',str(Path(d)/'other'),'import',str(csvpath)]),0)
   before=path.read_text()
   with patch('expense_tracker.storage.os.replace',side_effect=OSError('fail')):
    with self.assertRaises(StorageError): svc.storage.save(svc.list())
   self.assertEqual(path.read_text(),before)
 def test_import_invalid_lines(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'bad.csv'; p.write_text('id,date,amount,category,description\n,2024-01-01,1,food,ok\n,2024-01-01,1.001,food,bad\n,2024-01-01,2,food,extra,unquoted\n')
   import io,contextlib
   err=io.StringIO()
   with contextlib.redirect_stderr(err): code=main(['--file',str(Path(d)/'data'),'import',str(p)])
   self.assertNotEqual(code,0); self.assertIn('line 3',err.getvalue()); self.assertIn('line 4',err.getvalue()); self.assertIn('more fields',err.getvalue()); self.assertFalse((Path(d)/'data').exists())
