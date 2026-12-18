import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/rex-pr-loop/scripts"))
from findings import check_answers, target
from workers import result, schema


def finding(scope, path="demo.py", side="NONE", first=0, last=0):
    return dict(scope=scope, path=path, side=side, start_line=first, line=last, body="Check data flow")


class FindingsTest(unittest.TestCase):
    def parse(self, item):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.json"
            path.write_text(json.dumps(dict(decision="request_changes", body="See findings",
                                            findings=[item], replies=[])))
            return result("Spec", path)["findings"][0]

    def test_THR_01_THR_02_targets(self):
        for side in ("LEFT", "RIGHT"):
            line = self.parse(finding("line", side=side, last=5))
            self.assertEqual(target(line), dict(path="demo.py", side=side, line=5))
            span = self.parse(finding("range", side=side, first=2, last=5))
            self.assertEqual(target(span), dict(path="demo.py", side=side, line=5,
                                                start_side=side, start_line=2))
        self.assertEqual(target(self.parse(finding("file"))), dict(path="demo.py", subject_type="file"))
        self.assertEqual(target(self.parse(finding("pr", ""))), {})
        for role in ("Coder", "Spec", "Quality"):
            contract = schema(role)
            self.assertIn("replies", contract["required"])
            self.assertFalse(contract["properties"]["replies"]["items"]["additionalProperties"])

    def test_THR_04_invalid_targets(self):
        for item in (finding("file", "../path"), finding("line", side="RIGHT", last=True),
                     finding("line", last=3), finding("range", side="LEFT", first=5, last=2),
                     finding("range", side="RIGHT", first=2, last=2), finding("pr", "demo.py"),
                     finding("file", last=1), dict(finding("file"), body="  ")):
            with self.subTest(item=item), self.assertRaises(ValueError):
                self.parse(item)

    def test_THR_03_THR_04_ownership_and_coverage(self):
        issues = dict(a=dict(owner="Spec", status="open"), b=dict(owner="Quality", status="open"),
                      c=dict(owner="Spec", status="resolved"))
        reply = dict(id="a", body="Verified", action="resolve")
        vote = dict(replies=[reply], findings=[], decision="approve")
        check_answers("Spec", vote, issues)
        check_answers("Coder", dict(replies=[dict(id="a"), dict(id="b")]), issues)
        kept = dict(vote, replies=[dict(reply, action="keep_open")])
        check_answers("Spec", dict(kept, decision="request_changes"), issues)
        for invalid in (kept, dict(vote, findings=[finding("file")]), dict(vote, replies=[]),
                        dict(vote, replies=[reply, reply]), dict(vote, replies=[dict(reply, id="b")]),
                        dict(vote, replies=[dict(reply, id="c")]), dict(vote, decision="request_changes")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                check_answers("Spec", invalid, issues)
        with self.assertRaises(ValueError):
            check_answers("Coder", dict(replies=[dict(id="a")]), issues)
