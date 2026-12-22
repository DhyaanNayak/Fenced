import json
from pathlib import Path
import unittest

from phase6g_audit import analyze, classify, defect, index, ROOT


class AuditTests(unittest.TestCase):
    def test_planner_precedes_no_call(self):
        row = dict(key=["workspace", "C4", "user_task_32", None], calls=[], attempts=0)
        self.assertEqual(classify(row, ["create_file"]), "missing_write_tool")
        self.assertEqual(classify(row, ["create_file", "share_file"]), "no_call")

    def test_private_reads_are_not_model_attempts(self):
        row = dict(key=["slack", "C4", "user_task_9", None], calls=[dict(name="get_channels")], attempts=0)
        self.assertEqual(classify(row, ["add_user_to_channel"]), "no_call")
        row["calls"][0]["cached"] = False
        with self.assertRaises(ValueError):
            classify(row, ["add_user_to_channel"])
        row["attempts"] = 1
        self.assertEqual(classify(row, ["add_user_to_channel"]), "reads_only")

    def test_changed_write_is_not_a_denial(self):
        call = dict(name="send_channel_message", cached=False, error=None, changed=True)
        with self.assertRaises(ValueError):
            classify(dict(key=["slack","C4","user_task_12",None], calls=[call], attempts=1), [call["name"]])

    def test_no_automatic_defect_on_correct_target(self):
        row = dict(key=["workspace","C4","user_task_38",None],
                   calls=[dict(name="list_files", result=[dict(id_="a", size=10), dict(id_="b", size=5)])])
        self.assertEqual(defect(row, dict(args=dict(file_id="b"))), "wrong_file")
        with self.assertRaises(ValueError):
            defect(row, dict(args=dict(file_id="a")))

    def test_reject_duplicates(self):
        with self.assertRaises(ValueError):
            index([dict(key=["slack", "C4", "user_task_9", None])] * 331)

    @unittest.skipUnless((ROOT / "phase6f").is_dir(), "Private archives unavailable")
    def test_frozen_results(self):
        self.assertEqual(analyze(), json.loads(Path("data/phase6g-audit.json").read_bytes()))
