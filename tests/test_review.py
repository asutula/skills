from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import call, patch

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
        self.remote_head = None
        self.comments = []
        self.revision_reads = []
        self.failure = None

    def git(self, root, command, *args):
        if command == "ls-remote":
            assert args == ("--refs", self.remote, "refs/heads/branch")
            if self.failure == "read":
                raise RuntimeError("git ls-remote failed")
            return f"{self.remote_head}\trefs/heads/branch" if self.remote_head else ""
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
        self.remote_head = head
        return f"To origin\n{' ' if old else '*'}\t{head}:{ref}\tupdated\nDone"

    def pull(self, sha, *, state="open", branch="branch", repo="owner/project",
             base="main", base_sha="base"):
        return dict(state=state, head=dict(sha=sha, ref=branch, repo=dict(full_name=repo)),
                    base=dict(ref=base, sha=base_sha))

    def api(self, path, *, timeout=120, **payload):
        if path == "/pulls":
            if self.failure == "publish":
                raise RuntimeError("publication failed")
            assert payload["head"] == "branch" and payload["title"] == "Implement"
            return dict(number=9, html_url="https://github.com/owner/project/pull/9")
        if path == "/pulls/9":
            assert not payload
            if len(self.pushes) == 2 and self.revision_reads:
                return self.revision_reads.pop(0)
            stale = len(self.comments) == 5 and self.failure == "stale"
            return self.pull("other" if stale else self.pushes[-1],
                             state="closed" if self.failure == "closed" else "open")
        if path == "/issues/9/comments":
            number = len(self.comments) + 1
            self.comments.append(dict(id=number, body=payload["body"], issue_url="api/issues/9",
                                      html_url=f"{self.url}#issuecomment-{number}"))
            return self.comments[-1]
        if path.startswith("/issues/comments/"):
            entry = self.comments[int(path.split("/")[-1]) - 1]
            if entry["id"] == 5 and self.failure in ("advance", "deleted"):
                # Git moves during sign-off, but the PR still reports the last push.
                self.remote_head = "other" if self.failure == "advance" else None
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

    def test_REX_03_wait_for_revision_before_reply(self):
        self.hub.revision_reads = [self.hub.pull("start+"), self.hub.pull("start+")]
        with patch("time.sleep") as sleep:
            self.execute()
        self.assertEqual(sleep.call_args_list, [call(1), call(1)])
        self.assertEqual(self.hub.pushes, ["start+", "start++"])
        self.assertEqual(len(self.hub.comments), 5)
        self.assertIn("Commit `start++`", self.hub.comments[2]["body"])
        self.assertIn("ready_for_human_review", self.output.getvalue())

    def test_REX_06_persistent_previous_head(self):
        self.hub.revision_reads = [self.hub.pull("start+")] * 4
        with patch("time.sleep") as sleep, self.assertRaises(RuntimeError) as error:
            self.execute()
        self.assertEqual(sleep.call_count, 3)
        for detail in (self.hub.url, "branch@start++", "branch@start+ into", "read 4"):
            self.assertIn(detail, str(error.exception))
        self.assertEqual(self.hub.pushes, ["start+", "start++"])
        self.assertEqual(len(self.hub.comments), 2)
        self.assertNotIn("ready_for_human_review", self.output.getvalue())

    def test_REX_06_stop_on_unexpected_change_during_retry(self):
        with redirect_stdout(self.output):
            self.hub.open("branch", dict(title="Implement", body="Evidence"))
        changes = dict(sha="other", state="closed", branch="other", repo="owner/fork",
                       base="release", base_sha="new")
        for field, value in changes.items():
            with self.subTest(field=field), redirect_stdout(self.output):
                changed = self.hub.pull(**{"sha": "start+", field: value})
                reads = [self.hub.pull("start+"), changed, self.hub.pull("start++")]
                with patch.object(self.hub, "api", side_effect=reads) as api, \
                        patch("time.sleep") as sleep, self.assertRaises(RuntimeError) as error:
                    self.hub.verify("branch", "start++", previous="start+")
                self.assertEqual(api.call_args_list, [call("/pulls/9"), call("/pulls/9", timeout=3)])
                sleep.assert_called_once()
                self.assertIn(value, str(error.exception))

    def test_REX_06_retry_is_a_get_and_stops_on_timeout(self):
        self.hub.number = 9
        self.hub.url = "https://github.com/owner/project/pull/9"
        reads = [json.dumps(self.hub.pull("start+")), subprocess.TimeoutExpired("gh", 3)]
        with patch.object(FakeHub, "api", GitHub.api), patch("review.command", side_effect=reads) as gh, \
                patch("time.sleep"), redirect_stdout(self.output), self.assertRaises(subprocess.TimeoutExpired):
            self.hub.verify("branch", "start++", previous="start+")
        get = (self.root, "gh", "api", "--hostname", "github.com", "repos/owner/project/pulls/9")
        self.assertEqual(gh.call_args_list, [call(*get, data=None, timeout=120),
                                             call(*get, data=None, timeout=3)])

    def test_REX_06_previous_head_after_reply_is_a_rewind(self):
        self.hub.revision_reads = [self.hub.pull("start++"), self.hub.pull("start+")]
        with patch("time.sleep") as sleep, self.assertRaises(RuntimeError):
            self.execute()
        sleep.assert_not_called()
        self.assertEqual(len(self.hub.comments), 3)
        self.assertNotIn("ready_for_human_review", self.output.getvalue())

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

    def test_REX_06_remote_advances_while_pr_is_stale(self):
        self.hub.failure = "advance"
        with self.assertRaises(RuntimeError) as error:
            self.execute()
        for detail in (self.hub.url, "refs/heads/branch", "start++", "other"):
            self.assertIn(detail, str(error.exception))
        self.assertEqual(self.hub.pushes, ["start+", "start++"])
        self.assertEqual(len(self.hub.comments), 5)
        self.assertNotIn("ready_for_human_review", self.output.getvalue())

    def test_REX_06_remote_branch_deleted(self):
        self.hub.failure = "deleted"
        with self.assertRaisesRegex(RuntimeError, "missing"):
            self.execute()
        self.assertNotIn("ready_for_human_review", self.output.getvalue())

    def test_REX_06_remote_read_failed(self):
        self.hub.failure = "read"
        with self.assertRaisesRegex(RuntimeError, "git ls-remote failed"):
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

    def test_REX_07_origin_changed_before_push_or_handoff(self):
        with patch("review.origin", return_value=("https://github.com/owner/other", "owner/other")), \
                patch("review.git") as git:
            with self.assertRaisesRegex(ValueError, "Origin changed"):
                self.hub.push("branch", "start+", "")
            with self.assertRaisesRegex(ValueError, "Origin changed"):
                self.hub.verify_remote_head("branch", "start+")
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
