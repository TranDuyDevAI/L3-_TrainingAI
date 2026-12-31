import unittest
from AG08.memory import bind, demo, TemporaryDirectory, Path, datetime


class Memory(unittest.TestCase):
    def test_update(self):
        r = demo()
        self.assertEqual((r["rows"], r["rejected"], r["other_user"]), (1, 3, None))
        self.assertEqual(r["before"]["view"], "summary")
        self.assertEqual(r["reopened"]["view"], "trials")
        self.assertTrue(r["reopened"]["source"])
        self.assertIsNotNone(datetime.fromisoformat(r["reopened"]["updated_utc"]).tzinfo)

    def test_isolation(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "test.db"
            a, b = bind(db, 1), bind(db, 2)
            a("set_view", {"view": "summary"})
            b("set_view", {"view": "trials"})
            self.assertEqual(a("get_view", {})["view"], "summary")
            self.assertEqual(b("get_view", {})["view"], "trials")
            with self.assertRaises(ValueError):
                a("get_view", {"user_id": 2})

    def test_rejection(self):
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "test.db"
            with self.assertRaises(ValueError):
                bind(db, True)
            tool = bind(db, 1)
            for args in (None, {}, {"view": "summary", "source": "fake"},
                         {"view": "fake_secret"}, {"view": ["trials"]}):
                with self.assertRaisesRegex(ValueError, "^expected object$|^only summary or trials view allowed$"):
                    tool("set_view", args)
            self.assertIsNone(tool("get_view", {}))
