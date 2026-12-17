from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/rex-pr-loop/scripts"))
from review import GitHub, run_loop


class FakeHub(GitHub):
    def __init__(self, root):
        self.root = root
        self.repo = "owner/project"
        self.remote = "https://github.com/owner/project.git"
        self.base = "main"
        self.base_sha = "base"
        self.pushes = []
        self.comments = []
        self.failure = None

    def git(self, root, command, *args):
        assert command == "push" and "--porcelain" in args and args[-2] == "origin"
        head, ref = args[-1].split(":")
        assert ref == "refs/heads/branch"
        old = self.pushes[-1] if self.pushes else ""
        if self.failure == "collision" or (self.failure == "rewind" and old):
            old = "start"  # Still a fast-forward unless the push checks the lease.
        if self.failure == "up-to-date":
            return f"=\t{head}:{ref}\t[up to date]"
        leases = [arg for arg in args if arg.startswith("--force-with-lease=")]
        if leases and leases != [f"--force-with-lease={ref}:{old}"]:
            raise RuntimeError("stale lease")
        self.pushes.append(head)
        return f"To origin\n{' ' if old else '*'}\t{head}:{ref}\tupdated\nDone"

    def api(self, path, **payload):
        if path == "/pulls":
            if self.failure == "publish":
                raise RuntimeError("publication failed")
            assert payload["head"] == "branch" and payload["title"] == "Implement"
            return dict(number=9, html_url="https://github.com/owner/project/pull/9")
        if path == "/pulls/9":
            stale = len(self.comments) == 5 and self.failure == "stale"
            return dict(state="closed" if self.failure == "closed" else "open",
                        head=dict(sha="other" if stale else self.pushes[-1],
                                  ref="branch", repo=dict(full_name=self.repo)),
                        base=dict(ref=self.base, sha=self.base_sha))
        if path == "/issues/9/comments":
            number = len(self.comments) + 1
            self.comments.append(dict(id=number, body=payload["body"], issue_url="api/issues/9",
                                      html_url=f"{self.url}#issuecomment-{number}"))
            return self.comments[-1]
        if path.startswith("/issues/comments/"):
            entry = self.comments[int(path.split("/")[-1]) - 1]
            if self.failure == "edited" and len(self.comments) == 5:
                return dict(entry, body="approve")
            return entry
        raise AssertionError(path)


class LoopTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "worktree"
        self.root.mkdir()
        self.hub = FakeHub(self.root)
        self.log = []
        self.output = io.StringIO()
        self.fix = True
        self.failure = None

    def rex(self, cwd, *args, **kwargs):
        self.assertEqual(cwd, self.root)
        self.assertEqual(args[0], "rex")
        if args[1] == "wait":
            self.log.append(("wait", args[-1]))
            if self.failure == "timeout":
                raise subprocess.TimeoutExpired("rex", 3600)
            if self.failure == "worker":
                raise RuntimeError("worker failed")
            return b"{}"
        folder = Path(args[-3])
        label = folder.name
        self.log.append(("start", label))
        role, number = label.split("-")
        self.assertEqual(args[-1], "workspace-write" if role == "Coder" else "read-only")
        if label == "Coder-0":
            self.assertEqual(args[1], "new")
        else:
            self.assertEqual(args[1:4], ("run", "-s", "session-id"))
            self.assertTrue(self.hub.url)
        if role == "Coder":
            message = dict(decision="ready", title="Implement", body="Evidence",
                           files=["file"] if self.fix or number == "0" else [])
        else:
            request = label == "Quality-1"
            message = dict(decision="request_changes" if request else "approve", body=label)
        if self.failure == "invalid":
            message = {"decision": "approve"}
        if self.failure == "blocked" and role == "Quality":
            message = dict(decision="blocked", body="Need developer input")
        (folder / "result.json").write_text(json.dumps(message))
        window = dict(block_ids=[label])
        if args[1] == "new":
            return json.dumps(dict(session_id="session-id", initial_windows=[window]))
        return json.dumps(window)

    def execute(self, rounds=2):
        def commit(root, branch, old, files, title):
            return old + "+" if files else old

        with patch("workers.shutil.which", return_value="codex"), \
                patch("workers.command", side_effect=self.rex), patch("review.check_plan"), \
                patch("review.origin", return_value=(self.hub.remote, self.hub.repo)), \
                patch("review.git", side_effect=self.hub.git), \
                patch("review.commit", side_effect=commit), redirect_stdout(self.output):
            run_loop(self.root, "example", "branch", "start", self.hub, rounds)

    def test_REX_03_fix_and_REX_05_handoff(self):
        self.execute()
        self.assertEqual(self.hub.pushes, ["start+", "start++"])
        self.assertEqual(self.log[2:5], [("start", "Spec-1"), ("start", "Quality-1"),
                                         ("wait", "Spec-1")])
        self.assertEqual(len(self.hub.comments), 5)
        coder = (self.root.parent / "Coder-1/prompt").read_text()
        for comment in self.hub.comments[:2]:
            self.assertIn(comment["html_url"], coder)
        for reviewer in ("Spec", "Quality"):
            prompt = (self.root.parent / f"{reviewer}-2/prompt").read_text()
            self.assertIn(self.hub.comments[2]["html_url"], prompt)
            self.assertIn("base...start++", prompt)
        for comment in self.hub.comments[-2:]:
            self.assertIn("APPROVE", comment["body"])
            self.assertIn("start++", comment["body"])
        output = self.output.getvalue()
        summary = json.loads(output[output.index("{"):])
        self.assertEqual(summary, dict(ready_for_human_review=self.hub.url, commit="start++",
                                       sign_offs=[c["html_url"] for c in self.hub.comments[-2:]]))

    def test_REX_04_disagree(self):
        self.fix = False
        self.execute()
        self.assertEqual(self.hub.pushes, ["start+"])
        self.assertIn("REPLY", self.hub.comments[2]["body"])
        self.assertIn("ready_for_human_review", self.output.getvalue())

    def test_REX_06_stale(self):
        self.hub.failure = "stale"
        with self.assertRaisesRegex(RuntimeError, "head"):
            self.execute()
        self.assertNotIn("ready_for_human_review", self.output.getvalue())

    def test_REX_06_branch_already_exists(self):
        self.hub.failure = "collision"
        with self.assertRaisesRegex(RuntimeError, "stale lease"):
            self.execute()
        self.assertFalse(self.hub.pushes)
        self.assertFalse(hasattr(self.hub, "url"))

    def test_REX_06_rewind_after_verification(self):
        self.hub.failure = "rewind"
        with self.assertRaisesRegex(RuntimeError, "stale lease"):
            self.execute()
        self.assertEqual(self.hub.pushes, ["start+"])
        self.assertEqual(len(self.hub.comments), 2)
        self.assertNotIn("ready_for_human_review", self.output.getvalue())

    def test_REX_06_branch_already_at_proposed_head(self):
        self.hub.failure = "up-to-date"
        with self.assertRaisesRegex(RuntimeError, "already"):
            self.execute()
        self.assertFalse(hasattr(self.hub, "url"))

    def test_REX_06_closed(self):
        self.hub.failure = "closed"
        with self.assertRaisesRegex(RuntimeError, "PR state"):
            self.execute()
        self.assertEqual(len(self.log), 2)

    def test_REX_06_edited(self):
        self.hub.failure = "edited"
        with self.assertRaisesRegex(RuntimeError, "confirm"):
            self.execute()

    def test_REX_07_limit(self):
        with self.assertRaisesRegex(RuntimeError, "limit"):
            self.execute(rounds=1)
        self.assertEqual(len(self.hub.comments), 2)
        self.assertNotIn("ready_for_human_review", self.output.getvalue())

    def test_REX_07_publication_failure(self):
        self.hub.failure = "publish"
        with self.assertRaisesRegex(RuntimeError, "publication"):
            self.execute()
        self.assertEqual(len(self.log), 2)

    def test_REX_07_origin_changed_before_push(self):
        with patch("review.origin", return_value=("https://github.com/owner/other", "owner/other")), \
                patch("review.git") as git, self.assertRaisesRegex(ValueError, "Origin changed"):
            self.hub.push("branch", "start+", "")
        git.assert_not_called()

    def test_REX_07_failure(self):
        self.failure = "worker"
        with self.assertRaisesRegex(RuntimeError, "worker failed"):
            self.execute()
        self.assertFalse(self.hub.pushes)

    def test_REX_07_timeout(self):
        self.failure = "timeout"
        with self.assertRaises(subprocess.TimeoutExpired):
            self.execute()
        self.assertFalse(self.hub.pushes)

    def test_REX_07_invalid(self):
        self.failure = "invalid"
        with self.assertRaisesRegex(ValueError, "Invalid Coder"):
            self.execute()
        self.assertFalse(self.hub.pushes)

    def test_REX_07_blocked_reviewer(self):
        self.failure = "blocked"
        with self.assertRaisesRegex(RuntimeError, "Quality blocked"):
            self.execute()
        self.assertNotIn("ready_for_human_review", self.output.getvalue())
