import unittest
from concurrent.futures import ThreadPoolExecutor
from AG09.resume import demo, execute, TemporaryDirectory, Path, STEPS, json, sqlite3, closing


class Resume(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "runs.db"

    def test_trace(self):
        log = demo()
        self.assertEqual(log, json.loads(Path(__file__).with_name("trace.json").read_bytes()))
        self.assertEqual(log["first"]["checkpoints"], list(STEPS[:2]))
        self.assertEqual(log["resumed"]["effects"], list(STEPS[1:]))
        self.assertEqual(log["replay"]["events"], [[s, "skipped"] for s in STEPS])

    def test_atomic_rollback(self):
        for step in STEPS[1:]:
            with self.assertRaises(RuntimeError):
                execute(self.path, step, fail_before_commit=step)
            with closing(sqlite3.connect(self.path)) as db:
                for table in ("effects", "checkpoints"):
                    self.assertIsNone(db.execute(f"SELECT step FROM {table} WHERE run_id=? AND step=?",
                                                 (step, step)).fetchone())
            self.assertEqual(execute(self.path, step)["effects"], list(STEPS[1:]))

    def test_parallel_replay(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            runs = list(pool.map(lambda _: execute(self.path, "shared"), range(2)))
        self.assertEqual(sum(action == "committed" for r in runs for _, action in r["events"]), 3)
        self.assertTrue(all(r["status"] == "done" for r in runs))

    def test_independent_runs(self):
        for key in ["a", "b"]:
            self.assertEqual(execute(self.path, key)["events"], [[s, "committed"] for s in STEPS])
        with self.assertRaises(ValueError):
            execute(self.path, "")
