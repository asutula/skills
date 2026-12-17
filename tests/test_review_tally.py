import json
from pathlib import Path
import subprocess
import sys
import unittest


class ReviewTallyTest(unittest.TestCase):
    def assert_tally(self, snapshot, expected):
        result = subprocess.run(
            [sys.executable, "demo/review_tally.py"],
            cwd=Path(__file__).resolve().parents[1],
            input=json.dumps(snapshot).encode(),
            capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, expected)
        self.assertEqual(result.stderr, b"")

    def test_TALLY_01_mixed_findings(self):
        snapshot = {
            "findings": {
                "A": {"status": "open", "comments": [{"body": "Check the date."}]},
                "B": {"status": "resolved"},
                "C": {"status": "open"},
            },
            "approvals": [{"body": "Looks good."}],
        }
        self.assert_tally(snapshot, b"2 open, 1 resolved\n")

    def test_TALLY_02_empty_findings(self):
        self.assert_tally({"findings": {}}, b"0 open, 0 resolved\n")
