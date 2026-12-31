import unittest
from unittest.mock import Mock
from AG07.review import check, review, LABELS


class Review(unittest.TestCase):
    def test_order(self):
        spy = Mock(return_value="clear")
        result = review(spy, inject_error=True)
        spy.assert_called_once()
        self.assertEqual(result["rounds"][0]["gate"], "facts")
        self.assertIsNone(result["rounds"][0]["verdict"])
        self.assertEqual(result["status"], "accepted")

    def test_cap(self):
        spy = Mock(return_value="expand_label")
        result = review(spy, inject_error=True)
        self.assertEqual((len(result["rounds"]), spy.call_count), (3, 1))
        self.assertEqual(result["reason"], "round_limit")
        self.assertTrue(all(r["feedback"] for r in result["rounds"]))

    def test_readback_and_schema(self):
        path = Mock()
        path.read_bytes.return_value = b"{}"
        truth = {"improved": False}
        self.assertEqual(check(dict(label="AP", improved=0), truth, path)[0], "schema")
        path.write_text.assert_not_called()
        self.assertEqual(check(dict(label=LABELS[1], improved=False), truth, path)[0], "readback")

    def test_judge_error(self):
        self.assertEqual(review(Mock(side_effect=TimeoutError))["reason"], "judge_error")
