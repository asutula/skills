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
import agents
import run
from review import GitHub, run_loop
from hosted_ci import CHECKS
from overview import follow
from test_agents import response


def plan():
    return dict(tasks=[], progress={"remaining": 0})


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
        self.is_draft = True
        self.promotions = 0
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
        return dict(state=state, draft=self.is_draft, head=dict(sha=sha, ref=branch, repo=dict(full_name=repo)),
                    base=dict(ref=base, sha=base_sha))

    def graphql(self, query, **variables):
        if query == CHECKS:
            assert variables == {"id": "PR9", "after": None}
            ref = dict(refUpdateRule=None, rules=dict(pageInfo=dict(hasNextPage=False), nodes=[]))
            return dict(node=dict(headRefOid=self.pushes[-1], baseRefOid=self.base_sha,
                                  baseRef=ref, statusCheckRollup=None))
        assert "markPullRequestReadyForReview" in query and variables == {"id": "PR9"}
        self.promotions += 1
        self.is_draft = False
        return {"markPullRequestReadyForReview": {"pullRequest": {"id": "PR9", "isDraft": False}}}

    def api(self, path, /, *, timeout=120, **payload):
        if path == "/pulls":
            if self.failure == "publish":
                raise RuntimeError("publication failed")
            assert payload["head"] == "branch" and payload["title"] == "Implement"
            assert payload["draft"] is True
            return dict(number=9, node_id="PR9", html_url="https://github.com/owner/project/pull/9")
        if path == "/pulls/9":
            assert not payload
            if len(self.pushes) == 2 and self.revision_reads:
                return self.revision_reads.pop(0)
            stale = len(self.comments) == 6 and self.failure == "stale"
            return self.pull("other" if stale else self.pushes[-1],
                             state="closed" if self.failure == "closed" else "open")
        if path == "/issues/9/comments":
            number = len(self.comments) + 1
            self.comments.append(dict(id=number, body=payload["body"], issue_url="api/issues/9",
                                      html_url=f"{self.url}#issuecomment-{number}"))
            return self.comments[-1]
        if path.startswith("/issues/comments/"):
            entry = self.comments[int(path.split("/")[-1]) - 1]
            if entry["id"] == 6 and self.failure in ("advance", "deleted"):
                # Git moves during sign-off, but the PR still reports the last push.
                self.remote_head = "other" if self.failure == "advance" else None
            if self.failure == "edited" and len(self.comments) == 6:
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
        self.launches = {}
        self.output = io.StringIO()
        self.fix = True
        self.failure = None

    def milestones(self):
        path = self.root.parent / "overview.jsonl"
        return [json.loads(line)[1:] for line in path.read_text().splitlines()]

    def rex_wait(self, args, *, cwd, env, capture_output, timeout):
        self.assertEqual(cwd, self.root)
        self.assertEqual(args[:-1], ["rex", "wait", "-s", self.session, "--for", "60m", "--json"])
        self.log.append(("wait", args[-1]))
        if self.failure == "timeout":
            raise subprocess.TimeoutExpired("rex", timeout)
        if self.failure == "worker":
            return subprocess.CompletedProcess(args, 7, b'{"exit_code":7}')
        if self.failure in ("lost", "active", "missing") and args[-1] == "Coder-0":
            return subprocess.CompletedProcess(args, 1, b"")
        if self.failure == "unknown":
            return subprocess.CompletedProcess(args, 0, b'{"exit_code":false}')
        if self.failure == "conflict":
            return subprocess.CompletedProcess(args, 1, b'{"exit_code":0}')
        return subprocess.CompletedProcess(args, 0, b'{"exit_code":0}')

    def rex(self, cwd, *args, **kwargs):
        self.assertEqual(cwd, self.root)
        if args[:2] == ("git", "rev-parse"):
            return self.hub.pushes[-1].encode()
        if args[:2] == ("git", "status"):
            return b" M code" if self.failure == "dirty" and ("wait", "Spec-1") in self.log else b""
        if args[:2] == ("git", "diff"):
            self.assertIn("base...start+", args[4])
            return b"example diff"
        self.assertEqual(args[0], "rex")
        if args[1] == "new":
            self.assertEqual(args[args.index("--window") + 1], "Overview")
            self.assertIn("--keep-open", args)
            self.assertFalse(hasattr(self, "session"))
            if self.failure == "unidentified session":
                return b'{"session_id":""}'
            self.session = "session-id"
            self.window = "window:abc"
            return json.dumps(dict(session_id=self.session, initial_windows=[
                dict(window_id=self.window, block_ids=["main"])]))
        self.assertEqual(args[args.index("-s") + 1], self.session)
        if args[1:3] == ("window", "new"):
            self.assertIn("Overview · " + cwd.parent.name, args)
            self.assertIn("--focus=false", args)
            self.assertIn("--keep-open", args)
            self.window = "window:def"
            if self.failure == "malformed window":
                return b'{"window_id":"window:def","block_ids":"wrong"}'
            return json.dumps(dict(window_id=self.window, block_ids=["main"]))
        if args[1:3] == ("block", "rename"):
            self.assertEqual(args[-2:], ("main", "Overview"))
            return b""
        if args[1] == "split":
            label = args[args.index("--label") + 1]
            anchor = args[args.index("-b") + 1]
            self.assertEqual(anchor, "Coder" if label == "Quality" else "main")
            self.assertIn("--split=right" if label == "Coder" else "--split=below", args)
            self.assertIn("--focus=false", args)
            return json.dumps(dict(anchor_id=anchor, block_ids=[label]))
        if args[1] == "block":
            self.assertEqual(args[-3:], ("-b", "Coder-0", "process"))
            if self.failure == "timeout":
                return b'{"last_exit": null}'
            if self.failure == "active":
                return b'{"child":{"pid":42},"last_exit":{"exit_code":0}}'
            if self.failure == "missing":
                return b'null'
            if self.failure == "lost":
                return b'{"last_exit":{"exit_code":0}}'
            self.fail("Unexpected process lookup")
        self.assertEqual(args[1:], ("api", "call", "-s", self.session, "session.new_block", "-"))
        request = json.loads(kwargs["data"])
        options = request["options"]
        self.assertEqual(options["shell"], "none")
        self.assertIs(options["login"], False)
        self.assertIs(options["exit"]["on_completion"], False)
        folder = Path(options["command"][-3])
        label = folder.name
        self.assertEqual(request["label"], label)
        self.assertIn(label, request["idempotency_key"])
        self.assertIn(self.window, request["idempotency_key"])
        self.log.append(("start", label))
        if self.failure == "unidentified block":
            return b'{}'
        role, number = label.split("-")
        self.assertEqual(options["command"][-1], "workspace-write" if role == "Coder" else "read-only")
        if label != "Coder-0":
            self.assertTrue(self.hub.url)
        if role == "Coder":
            message = dict(decision="ready", title="Implement", body="Evidence",
                           files=["file"] if self.fix or number == "0" else [])
        else:
            request = label == "Quality-1"
            message = dict(decision="request_changes" if request else "approve", body=label)
        message["replies"] = []
        if label == "Coder-1":
            message["replies"] = [dict(id="Quality-1-1", body="Fixed or explained")]
        if role != "Coder":
            message["findings"] = []
        if label == "Quality-1":
            message["findings"] = [dict(scope="pr", path="", side="NONE", line=0,
                                        start_line=0, body="Missing coverage")]
        if label == "Quality-2":
            message["replies"] = [dict(id="Quality-1-1", action="resolve", body="Verified")]
        if self.failure == "invalid":
            message = {"decision": "approve"}
        if self.failure == "blocked" and role == "Quality":
            message.update(decision="blocked", body="Need developer input")
        agent = json.loads((folder / "agent.json").read_text())["agent"]
        self.assertEqual(options["command"][-2], agent)
        # Exercise the real detached launcher up to the process boundary.
        with patch.object(Path, "cwd", return_value=cwd), patch("agents.os") as process:
            agents.execute(folder, *options["command"][-2:])
            process.execve.assert_called_once()
            self.launches[label] = process.execve.call_args.args[1]
        if self.failure == "selection" and label == "Quality-1":
            event = {"type": "error", "message": "The requested effort is unavailable for this model"}
            (folder / "events.jsonl").write_text(json.dumps(event) + "\n")
            return json.dumps(dict(block_id=self.block_prefix + label))
        response(agent, folder, message)
        return json.dumps(dict(block_id=self.block_prefix + label))

    def execute(self, rounds=2, choices=None, session=None):
        self.block_prefix = "block:" if session else ""
        if session:
            self.session = session

        def commit(root, branch, old, files, title):
            return old + "+" if files else old

        with patch("workers.shutil.which", side_effect=lambda tool: tool), \
                patch("workers.subprocess.run", side_effect=self.rex_wait), \
                patch("workers.command", side_effect=self.rex), patch("workspace.check_plan", return_value=plan()), \
                patch("review.origin", return_value=(self.hub.remote, self.hub.repo)), \
                patch("review.git", side_effect=self.hub.git), \
                patch("review.commit", side_effect=commit), redirect_stdout(self.output):
            run_loop(self.root, "example", "branch", "start", self.hub, rounds, choices, session)

    def test_SES_01_SES_05_shared_review_loop(self):
        with patch("view.command", return_value=b'{"window_id":"window:a","block_ids":["block:b"]}') as tab:
            self.execute(session="session:123")
        tab.assert_called_once()
        self.assertEqual(tab.call_args.args[1:], ("rex", "api", "call", "-s", "session:123",
                                                  "session.new_window", "-"))
        request = json.loads(tab.call_args.kwargs["data"])
        self.assertFalse(request["focus"])
        self.assertEqual(request["window_label"], "PR #9 · " + self.root.parent.name)
        self.assertIn("window:def", request["idempotency_key"])
        self.assertIn("rex capture -s session:123 -b block:Coder-0 --trim", self.milestones()[1][2])
        self.assertIn(("wait", "block:Quality-2"), self.log)
        self.assertIn("ready_for_human_review", self.output.getvalue())

    def test_SES_03_unconfirmed_window(self):
        self.failure = "malformed window"
        with self.assertRaisesRegex(RuntimeError, "Missing Rex block ID"):
            self.execute(session="session:123")
        self.assertFalse(self.log)
        self.assertFalse(self.hub.pushes)

    def test_ACT_02_ACT_06_mixed_team(self):
        self.execute(choices={"Coder": {"agent": "opencode"}, "Spec": {"agent": "codex"},
                              "Quality": {"agent": "claude"}})
        run = self.root.parent
        panes = json.loads((run / "panes.json").read_text())["panes"]
        self.assertEqual(set(panes), {"Coder", "Spec", "Quality", "Overview"})
        self.assertEqual(len(list(run.glob("*/block.json"))), 6)
        self.assertIn("example diff", (run / "Quality-2/prompt").read_text())
        discussion = json.loads((run / "discussion.json").read_text())
        finding = discussion["findings"]["Quality-1-1"]
        self.assertEqual(finding["status"], "resolved")
        self.assertEqual(len(finding["comments"]), 3)
        for sign_off in discussion["approvals"][-2:]:
            self.assertIn("start++", sign_off["body"])
        self.assertIn("ready_for_human_review", self.output.getvalue())

    def test_ACT_05_edited_review_checkout(self):
        self.failure = "dirty"
        with self.assertRaisesRegex(RuntimeError, "checkout changed"):
            self.execute()
        self.assertFalse(self.hub.comments)
        self.assertTrue(self.hub.is_draft)

    @unittest.skipIf(sys.version_info < (3, 11), "TOML needs Python 3.11")
    def test_TEAM_06_preview_matches_each_turn(self):
        path = self.root.parent / "team.toml"
        path.write_text('[coder]\nagent="codex"\nmodel="example"\nreasoning="high"\n'
                        '[reviewers.spec]\nagent="codex"\nmodel="example"\nreasoning="medium"\n'
                        '[reviewers.quality]\nagent="opencode"\nmodel="vendor/id"\nreasoning="deep-v2"\n')
        with patch.object(Path, "cwd", return_value=self.root), \
                patch("run.git", side_effect=[str(self.root), "start"]), patch("run.changed", return_value=set()), \
                patch("run.origin", return_value=(self.hub.remote, self.hub.repo)), \
                patch("workspace.check_plan", return_value=plan()), patch("builtins.print") as output:
            run.main(["example", "--team", str(path)])
        preview = json.loads(output.call_args_list[0].args[0])["team"]
        self.execute(choices=agents.team(path))
        self.assertEqual(json.loads((self.root.parent / "panes.json").read_text())["team"], preview)
        self.assertEqual(set(self.launches), {"Coder-0", "Coder-1", "Spec-1", "Spec-2", "Quality-1", "Quality-2"})
        for label, args in self.launches.items():
            role = label.split("-")[0]
            choice = preview[role]
            self.assertEqual(json.loads((self.root.parent / label / "agent.json").read_text()), choice)
            self.assertEqual(args[0], choice["agent"])
            model = args[args.index("--model") + 1]
            if role == "Quality":
                self.assertEqual(model, "vendor/id#deep-v2")
                self.assertEqual(args[-2:], ["--agent", "rex-review"])
            else:
                self.assertEqual(model, "example")
                self.assertEqual(args[args.index("-c") + 1], f'model_reasoning_effort="{choice["reasoning"]}"')
                self.assertEqual(args[args.index("--sandbox") + 1],
                                 "read-only" if role == "Spec" else "workspace-write")
        self.assertIn("ready_for_human_review", self.output.getvalue())

    def test_TEAM_07_rejected_selection_stops_review(self):
        self.failure = "selection"
        choices = agents.team()
        choices["Quality"].update(model="example", reasoning="high")
        with self.assertRaisesRegex(RuntimeError, "Quality-1.*codex reported error"):
            self.execute(choices=choices)
        self.assertIn('model_reasoning_effort="high"', self.launches["Quality-1"])
        self.assertEqual([label for action, label in self.log if action == "start"],
                         ["Coder-0", "Spec-1", "Quality-1"])
        self.assertEqual(len(self.hub.pushes), 1)
        self.assertFalse(self.hub.comments)
        self.assertTrue(self.hub.is_draft)
        self.assertNotIn("ready_for_human_review", self.output.getvalue())

    def test_REX_03_fix_and_REX_05_handoff(self):
        self.execute()
        self.assertEqual(self.hub.pushes, ["start+", "start++"])
        self.assertEqual(self.log[2:4], [("start", "Spec-1"), ("start", "Quality-1")])
        self.assertCountEqual(self.log[4:6], [("wait", "Spec-1"), ("wait", "Quality-1")])
        self.assertEqual(len(self.hub.comments), 6)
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
        self.assertEqual(len(self.hub.comments), 6)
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
        self.hub.draft = True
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
        self.assertEqual(len(self.hub.comments), 6)
        self.assertNotIn("ready_for_human_review", self.output.getvalue())
        self.assertEqual(self.milestones()[-1][0], "error")
        self.assertNotIn("done", [state for state, *_ in self.milestones()])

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

    def test_OBS_01_OBS_02_OBS_05_overview(self):
        self.execute()
        rows = self.milestones()
        self.assertEqual(rows[0], ["working", "Change", "example"])
        self.assertIn(f"rex capture -s {self.session} -b Coder-0 --trim --unwrap", rows[1][2])
        for label in ("Coder-0", "Spec-1", "Quality-1", "Coder-1", "Spec-2", "Quality-2"):
            self.assertIn(label, [title for _, title, _ in rows])
            mapping = self.root.parent / label / "block.json"
            self.assertEqual(json.loads(mapping.read_text()), dict(session=self.session, block=label))
        self.assertIn(["working", "Round 2 of 2", "Reviewing start++"], rows)
        self.assertIn(["working", "Quality-1", "Requested changes"], rows)
        self.assertEqual(rows[-1][0], "done")
        self.assertIn(self.hub.url, rows[-1][2])
        for comment in self.hub.comments[-2:]:
            self.assertIn(comment["html_url"], [detail for _, _, detail in rows])
        with redirect_stdout(io.StringIO()) as terminal:
            self.assertEqual(follow(self.root.parent / "overview.jsonl", 0), 0)
        self.assertIn("7501;state=done", terminal.getvalue())
        self.assertNotIn("Evidence", terminal.getvalue())

    def test_OBS_03_lost_wait_receipt(self):
        self.failure = "lost"
        self.execute()
        self.assertEqual(self.log.count(("start", "Coder-0")), 1)
        self.assertEqual(self.milestones()[-1][0], "done")

    def test_OBS_04_no_default_session(self):
        self.failure = "unidentified session"
        with self.assertRaisesRegex(RuntimeError, "Missing Rex session ID"):
            self.execute()
        self.assertFalse(self.log)

    def test_OBS_04_no_default_block(self):
        self.failure = "unidentified block"
        with self.assertRaisesRegex(RuntimeError, "Missing Rex block ID for Coder-0"):
            self.execute()
        self.assertEqual(self.log, [("start", "Coder-0")])
        self.assertFalse(self.hub.pushes)

    def test_OBS_04_interrupted_runner(self):
        path = self.root.parent / "overview.jsonl"
        path.write_text('["12:00:00", "working", "Coder-0", "Implementing"]\n["partial"')
        with patch("overview.os.kill", side_effect=ProcessLookupError), \
                redirect_stdout(io.StringIO()) as terminal:
            self.assertEqual(follow(path, 123), 1)
        self.assertIn("7501;state=error", terminal.getvalue())
        self.assertIn("Interrupted", terminal.getvalue())
        self.assertNotIn("7501;state=done", terminal.getvalue())

    def test_OBS_04_malformed_receipt(self):
        self.failure = "unknown"
        with self.assertRaisesRegex(RuntimeError, "No confirmed exit"):
            self.execute()
        self.assertFalse(self.hub.pushes)

    def test_OBS_04_conflicting_status(self):
        self.failure = "conflict"
        with self.assertRaisesRegex(RuntimeError, "Conflicting Rex exit"):
            self.execute()
        self.assertFalse(self.hub.pushes)

    def test_OBS_04_missing_process(self):
        self.failure = "missing"
        with self.assertRaisesRegex(RuntimeError, "No confirmed exit"):
            self.execute()
        self.assertFalse(self.hub.pushes)

    def test_OBS_04_active_child_with_prior_exit(self):
        self.failure = "active"
        with self.assertRaisesRegex(RuntimeError, "No confirmed exit"):
            self.execute()
        self.assertFalse(self.hub.pushes)

    def test_REX_07_OBS_04_failure(self):
        self.failure = "worker"
        with self.assertRaisesRegex(RuntimeError, "exited with code 7"):
            self.execute()
        self.assertIn("Coder-0", self.milestones()[-1][2])
        self.assertEqual(self.milestones()[-1][0], "error")
        self.assertFalse(self.hub.pushes)

    def test_REX_07_timeout(self):
        self.failure = "timeout"
        with self.assertRaisesRegex(RuntimeError, "still be running"):
            self.execute()
        self.assertFalse(self.hub.pushes)

    def test_REX_07_invalid(self):
        self.failure = "invalid"
        with self.assertRaisesRegex(RuntimeError, "Invalid Coder"):
            self.execute()
        self.assertFalse(self.hub.pushes)

    def test_REX_07_blocked_reviewer(self):
        self.failure = "blocked"
        with self.assertRaisesRegex(RuntimeError, "Quality blocked"):
            self.execute()
        feed = (self.root.parent / "activity.jsonl").read_text()
        self.assertIn('["Quality", "Quality-1", "blocked"', feed)
        self.assertNotIn("ready_for_human_review", self.output.getvalue())
