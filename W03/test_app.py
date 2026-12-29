import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from W03.app import dispatch, report


class Controls(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def test_stop(self):
        (self.home/"STOP").touch()
        self.assertEqual(dispatch("CUDA",home=self.home)["status"],"disabled")
        self.assertEqual(report(self.home),[])

    def test_invalid(self):
        self.assertEqual(dispatch("",home=self.home)["status"],"dead_letter")

    @patch("W03.app.subprocess.run")
    def test_manual_retry(self, run):
        text = "unknown event"
        first = dispatch(text,home=self.home,timeout=0)
        self.assertEqual(first["error"],"deadline")
        self.assertEqual(first,dispatch(text,home=self.home))
        run.assert_not_called()
        run.return_value.stdout = json.dumps(dict(result=dict(route="ESCALATE",reason="uncertain")))
        second = dispatch(text,home=self.home,replay=True)
        self.assertEqual(second["status"],"review")
        self.assertEqual(second,dispatch(text,home=self.home,replay=True))
        run.assert_called_once()
        self.assertEqual(len(report(self.home)),1)
        self.assertNotIn(text,str(report(self.home)))
