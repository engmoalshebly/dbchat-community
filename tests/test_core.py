import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from dbchat_community.core import ask, create_example_db, date_range, local_model_intent


class CommunityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=Path(self.temp.name)/"demo.db"
        create_example_db(self.db)
    def tearDown(self):
        self.temp.cleanup()
    def test_examples(self):
        cases=[
            ("كم عدد الفروع؟",[(3,)]),
            ("What were total sales in 2025?",[(32000,)]),
            ("ما إجمالي المبيعات في نوفمبر ٢٠٢٦؟",[(56000,)]),
            ("كم طلبا تم في الشهر الماضي؟",[(4,)]),
            ("How many refunded orders in November 2026?",[(1,)]),
            ("How many orders in October 2026?",[(2,)]),
            ("ما متوسط قيمة الطلب المدفوع في نوفمبر 2026؟",[(18666.67,)]),
        ]
        for q,expected in cases:
            with self.subTest(q=q):
                result=ask(self.db,q)
                self.assertTrue(result["ok"],result)
                self.assertEqual(result["rows"],expected)
    def test_grouped(self):
        result=ask(self.db,"ما المبيعات لكل فرع في 2025؟")
        self.assertTrue(result["ok"],result)
        self.assertEqual([x[1] for x in result["rows"]],[15000,10000,7000])
    def test_missing_period(self):
        self.assertFalse(ask(self.db,"What were total sales?")["ok"])
        self.assertFalse(ask(self.db,"ما إجمالي المبيعات في نوفمبر؟")["ok"])
        self.assertFalse(ask(self.db,"What were total sales in 2025 and 2026?")["ok"])
    def test_dates(self):
        self.assertEqual(date_range("last month",date(2027,1,1)),("2026-12-01","2027-01-01"))
        self.assertEqual(date_range("ديسمبر ٢٠٢٦",date(2027,1,1)),("2026-12-01","2027-01-01"))
    def test_unsupported(self):
        self.assertFalse(ask(self.db,"What are our expenses?")["ok"])
        self.assertFalse(ask(self.db,"")["ok"])
        self.assertFalse(ask(self.db,"x"*501)["ok"])
    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError): create_example_db(self.db)
    def test_model_invalid_intent(self):
        class Fake:
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def read(self,*args): return b'{"message":{"content":"{\\"intent\\":\\"not_a_query\\"}"}}'
        with patch("urllib.request.urlopen",return_value=Fake()):
            self.assertIsNone(local_model_intent("other"))
    def test_model_valid_intent(self):
        with patch("dbchat_community.core.local_model_intent",return_value="sales"):
            result=ask(self.db,"revenue 2025",model=True)
            self.assertEqual(result["rows"],[(32000,)])
    def test_no_user_sql(self):
        before=self.db.read_bytes()
        ask(self.db,"How many orders in 2025?")
        self.assertEqual(self.db.read_bytes(),before)
        self.assertFalse(ask(self.db,"Unsupported question: SELECT * FROM orders")["ok"])


if __name__=="__main__":
    unittest.main()
