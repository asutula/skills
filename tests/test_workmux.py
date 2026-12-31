"""Workmux PR loop scenarios with local Git and simulated workmux/GitHub."""

import argparse
import contextlib
import io
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/workmux-pr-loop/scripts"))
import checks
import loop
import plan
import pull
import team
import threads
sys.path.pop(0)


class OrchestratorTab(unittest.TestCase):
    def start(self, home, *args):
        with contextlib.ExitStack() as stack:
            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            stack.enter_context(patch.object(Path, "home", return_value=home))
            stack.enter_context(patch.object(sys, "argv", ["loop.py", "start", *args]))
            stack.enter_context(patch.object(sys, "stdin", io.StringIO("plain prompt")))
            stack.enter_context(patch.object(loop.shutil, "which", side_effect=lambda tool:
                                None if tool == "openspec" and "--change" not in args else "tool"))
            stack.enter_context(patch.object(loop, "run", return_value=str(Path.cwd())))
            stack.enter_context(patch.object(pull, "origin", return_value=("url", "org/repo")))
            stack.enter_context(patch.object(pull, "base_revision", return_value=("main", "abc")))
            stack.enter_context(patch.object(loop, "dashboard", return_value=self.dashboard))
            stack.enter_context(patch.object(loop, "activity"))
            stack.enter_context(patch.object(plan, "transfer"))
            launch = stack.enter_context(patch.object(loop, "launch"))
            loop.main()
            launch.assert_called_once()
            return launch.call_args.args[1]

    def test_WMX_21_route_by_cli_id_and_role(self):
        with tempfile.TemporaryDirectory() as tmp:
            flags = ("--review-task", "8", "engineering", "Trace retries.",
                     "--review-task", "9", "behavior", "Verify empty reports.")
            with self.assertRaisesRegex(ValueError, "requires --change"):
                self.start(Path(tmp), "csv", *flags)
            state = self.start(Path(tmp), "--change", "csv", *flags)
            self.assertEqual(state["review_tasks"], {"8": {"engineering": "Trace retries."},
                                                     "9": {"behavior": "Verify empty reports."}})
            self.assertEqual(plan.assigned(state, "coder"), {"8", "9"})
            self.assertEqual(plan.assigned(state, "engineering"), {"8"})
            self.assertEqual(plan.assigned(state, "behavior"), {"9"})

    dashboard = dict(server="unix:///test", session="session:team")
    view = dict(session_id="session:source", active_window_id="window:other", windows=[
        dict(window_id=f"window:{name}", layers=[dict(blocks=[dict(block_id=f"block:{name}")])])
        for name in ("other", "caller")])

    def test_WMX_16_full_name_on_caller_only(self):
        change = "implement-a-change-longer-than-the-worktree-slug"
        with tempfile.TemporaryDirectory() as tmp, patch.object(team, "run") as rex:
            rex.return_value = json.dumps(self.view)
            self.start(Path(tmp), "--change", change, "--orchestrator-pane", "block:caller")
            self.assertEqual(rex.call_count, 2)
            rex.assert_called_with("rex", "-S", "unix:///test", "window", "rename",
                                   "-s", "session:source", "window:caller", change)

    def test_WMX_17_42_plain_prompt_without_openspec_or_unverified_pane(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(team, "run") as rex:
            rex.return_value = json.dumps(self.view)
            state = self.start(Path(tmp), "export", "--orchestrator-pane", "block:caller")
            self.assertNotIn("workflow.jsonl", loop.assignment(state, "coder"))
            self.start(Path(tmp), "--change", "export")
            rex.assert_not_called()
            self.start(Path(tmp), "--change", "export", "--orchestrator-pane", "block:missing")
            rex.return_value = json.dumps(dict(self.view, session_id="session:team"))
            self.start(Path(tmp), "--change", "export", "--orchestrator-pane", "block:caller")
            self.assertEqual([call.args[4] for call in rex.call_args_list], ["ls", "ls"])

    def test_WMX_17_rename_failure_preserves_launch(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(team, "run") as rex:
            rex.side_effect = [json.dumps(self.view), RuntimeError("closed window")]
            self.start(Path(tmp), "--change", "export", "--orchestrator-pane", "block:caller")
            log = next(Path(tmp).glob(".local/state/workmux-pr-loop/*/progress"))
            self.assertIn("closed window", log.read_text())


class LoopFixture(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.folder = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.root = self.folder / "source"
        self.remote = str(self.folder / "remote.git")
        team.run("git", "init", "-q", "-b", "main", self.root)
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.org")
        self.git("config", "commit.gpgsign", "false")
        with (self.root / ".git/info/exclude").open("a") as exclude:
            print(".workmux/", file=exclude)
        self.git("commit", "-qm", "base", "--allow-empty")
        self.git("clone", "--bare", ".", self.remote)
        self.git("remote", "add", "origin", self.remote)
        self.base = self.git("rev-parse", "HEAD")
        self.state = dict(repo="test/export", remote=self.remote, head=self.base, base="main",
                          base_sha=self.base, team=dict(members={}), stage="code-1",
                          requests=[], resolved=[], prompt="Export {{csv}}\nInclude empty exports")
        self.members = self.state["team"]["members"]
        self.draft = True
        self.posts = []
        self.answers = []
        self.discussions = {}
        self.mutations = []
        self.add_thread(1)  # An unrelated human discussion on the first page.
        self.turns = []
        self.head_override = None
        self.checks = []
        self.checked_heads = []
        stack.enter_context(patch.object(checks, "run", self.graphql))
        stack.enter_context(patch.object(threads, "run", self.thread_api))
        stack.enter_context(patch.object(pull, "origin", return_value=(self.remote, "test/export")))
        stack.enter_context(patch.object(pull, "api", self.api))
        stack.enter_context(patch.object(pull, "run", self.command))
        stack.enter_context(patch.object(loop, "run", self.command))
        stack.enter_context(patch.object(loop, "dispatch", self.dispatch))
        stack.enter_context(patch.object(loop, "activity", lambda _: dict.fromkeys(self.members, "done")))

    def add_thread(self, number):
        self.discussions[number] = dict(id=f"thread-{number}", viewerCanResolve=True,
                                        isResolved=False, root=dict(nodes=[dict(id=f"root-{number}")]),
                                        latest=dict(nodes=[dict(id=f"root-{number}")]))

    def thread_api(self, *args, data):
        self.assertIn("graphql", args)
        body = json.loads(data)
        variables = body["variables"]
        if "resolveReviewThread" in body["query"]:
            target = variables["thread"]
            self.mutations.append(target)
            thread = next(t for t in self.discussions.values() if t["id"] == target)
            self.assertFalse(thread["isResolved"])
            thread["isResolved"] = True
            return json.dumps(dict(data=dict(resolveReviewThread=dict(thread=thread))))
        self.assertIn("reviewThreads", body["query"])
        self.assertEqual((variables["owner"], variables["repo"], variables["number"]),
                         ("test", "export", 9))
        start = int(variables["after"] or 0)
        nodes = list(self.discussions.values())
        page = dict(nodes=nodes[start:start + 1], totalCount=len(nodes),
                    pageInfo=dict(hasNextPage=start + 1 < len(nodes), endCursor=str(start + 1)))
        pr = dict(headRefOid=self.state["head"], reviewThreads=page)
        return json.dumps(dict(data=dict(repository=dict(pullRequest=pr))))

    def graphql(self, *args, data):
        self.assertIn("graphql", args)
        variables = json.loads(data)["variables"]
        self.assertEqual((variables["owner"], variables["repo"]), ("test", "export"))
        head = variables["head"]
        self.checked_heads.append(head)
        # One item per page to exercise later-page failures.
        start = int(variables.get("after", 0))
        more = start + 1 < len(self.checks)
        page = dict(nodes=self.checks[start:start + 1], totalCount=len(self.checks),
                    pageInfo=dict(hasNextPage=more, endCursor=str(start + 1)))
        commit = dict(oid=head, statusCheckRollup=dict(contexts=page) if self.checks else None)
        return json.dumps(dict(data=dict(repository=dict(object=commit))))

    def approval(self, role, **fields):
        decisions = {str(c["id"]): dict(action="resolve", body="Verified on the revised head")
                     for c in self.state["requests"] if c["role"] == role}
        extra = {}
        if role == "engineering":
            extra["evidence"] = {"csv.txt": "Checked header and quoting against existing format"}
        self.write(role, verdict="approve", comments=[], threads=decisions, **extra, **fields)

    def brief(self, role):
        return next(text for name, _, text in reversed(self.turns) if name == role)

    def approve(self):
        for role in team.REVIEWERS:
            self.approval(role)
        self.advance()

    def git(self, *args, cwd=None):
        return team.run("git", *args, cwd=cwd or self.root)

    def command(self, program, *args, **kw):
        if program == "git":
            return self.git(*args, **kw)
        self.assertEqual((program, *args[:2]), ("gh", "pr", "ready"))
        self.draft = False

    def dispatch(self, directory, state, role, brief):
        self.turns.append((role, state["head"], brief))
        if role not in self.members:
            path = self.folder / role
            self.git("worktree", "add", "-b", role, path, state["head"])
            self.members[role] = dict(branch=role, path=str(path), pane=role)
            (path / ".workmux").mkdir()
        elif role != "coder":
            self.git("merge", "--ff-only", state["head"], cwd=self.folder / role)

    def api(self, repo, path, **kwargs):
        if path == "/pulls":
            self.assertTrue(kwargs["draft"])
            return dict(number=9, html_url="https://github.com/test/export/pull/9")
        if path == "/pulls/9":
            branch = self.members["coder"]["branch"]
            head = self.head_override or self.git("rev-parse", branch, cwd=self.remote)
            return dict(state="open", draft=self.draft, base=dict(ref="main", sha=self.base),
                        head=dict(repo=dict(full_name=repo), ref=branch, sha=head))
        if path == "/pulls/9/reviews":
            self.assertEqual(kwargs["event"], "COMMENT")
            index = len(self.posts)
            post = dict(kwargs, id=index, state="COMMENTED", html_url=f"review-{index}")
            self.posts.append(post)
            return post
        if path.endswith("/replies"):
            number = int(path.split("/")[4])
            self.answers.append(kwargs["body"])
            node = f"reply-{len(self.answers)}"
            self.discussions[number]["latest"] = dict(nodes=[dict(id=node)])
            return dict(in_reply_to_id=number, html_url=f"reply/{number}", node_id=node)
        index = int(path.split("/")[4])
        if path.endswith("/comments?per_page=100"):
            posted = []
            for c in self.posts[index]["comments"]:
                number = 76 + len(self.discussions)
                self.add_thread(number)
                posted.append(dict(id=number, node_id=f"root-{number}", html_url=f"finding/{number}",
                                   path=c["path"], body=c["body"]))
            return posted
        return self.posts[index]

    def write(self, role, **fields):
        target = self.folder / role / ".workmux" / (self.state["stage"] + ".json")
        target.write_text(json.dumps(dict(body="Verified", head=self.state["head"]) | fields))

    def code(self, content, *, task_evidence=None, **replies):
        self.write("coder", title="Export CSV", replies=replies, task_evidence=task_evidence or {})
        path = self.folder / "coder"
        (path / "csv.txt").write_text(content)
        self.git("add", "csv.txt", cwd=path)
        self.git("commit", "-qm", "export", cwd=path)
        self.advance()

    def advance(self):
        loop.advance(self.folder, self.state, self.state["stage"])

    def request_fix(self):
        self.approval("behavior")
        self.approval("engineering")
        self.write("failure", verdict="request_changes", comments=[
            dict(path="csv.txt", line=1, side="RIGHT", body="Include header")])
        self.advance()


class WorkmuxLoop(LoopFixture):
    def setUp(self):
        super().setUp()
        loop.launch(self.folder, self.state)

    def test_WMX_18_20_evidence_required_even_on_approval(self):
        self.code("header")
        brief = self.brief("engineering")
        for topic in ("AGENTS.md", "architecture", "OKF", "tooling", "module boundaries",
                      "duplication", "maintainability", "Subjective preferences"):
            self.assertIn(topic, brief)
        self.approval("behavior")
        self.approval("failure")
        for evidence in (None, {}, {"csv.txt": " "}, {"": "looks fine"}):
            self.write("engineering", verdict="approve", comments=[], evidence=evidence)
            with self.assertRaises(ValueError):
                self.advance()
        self.assertEqual(self.posts, [])
        self.write("engineering", verdict="approve", comments=[],
                   evidence={"csv.txt": "Private assessment of the existing header format"},
                   body="Header format is consistent. Optional suggestion to shorten the name.")
        with contextlib.redirect_stdout(io.StringIO()) as output:
            loop.inspect(self.state, False)
        self.assertIn("Private assessment", output.getvalue())
        self.advance()
        self.assertIn("Optional suggestion", self.posts[-1]["body"])
        self.assertNotIn("Private assessment", json.dumps(self.posts))
        self.assertFalse(self.mutations)
        self.assertEqual(self.state["stage"], "ready")

    def test_WMX_19_20_engineering_blockers_and_resolution(self):
        self.code("unsafe")
        evidence = {"docs/export.md": "Private assessment of the escaping rule"}
        finding = dict(path="csv.txt", line=1, side="RIGHT",
                       body="The export policy requires escaping commas. Use the shared writer.")
        self.approval("behavior")
        self.approval("failure")
        for extra in ({}, {"basis": "preference"}):
            self.write("engineering", verdict="request_changes", evidence=evidence,
                       comments=[finding | extra])
            with self.assertRaisesRegex(ValueError, "Engineering blockers"):
                self.advance()
        self.assertFalse(self.posts)
        self.write("engineering", verdict="request_changes", evidence=evidence,
                   comments=[dict(finding, basis="violation")])
        self.advance()
        self.assertTrue(self.draft)
        self.assertEqual(self.state["requests"][0]["role"], "engineering")
        self.assertIn("Documented violation", self.brief("coder"))
        self.assertIn("shared writer", self.brief("coder"))
        self.assertNotIn("Private assessment", self.brief("coder"))
        self.assertEqual(self.posts[-1]["comments"][0].keys(), finding.keys())
        self.code("comma fix", **{"77": "Escaped commas"})
        self.assertIn("Escaped commas", self.brief("engineering"))
        self.assertNotIn("Escaped commas", self.brief("failure"))
        self.approval("behavior")
        self.approval("failure")
        for basis in ("preference", "defect"):
            decision = dict(action="keep_open", basis=basis, body="Quoted commas still split a row")
            self.write("engineering", verdict="request_changes", comments=[],
                       evidence=evidence, threads={"77": decision})
            if basis == "preference":
                with self.assertRaisesRegex(ValueError, "Engineering blockers"):
                    self.advance()
        self.advance()
        self.assertIn("Engineering defect", self.answers[-1])
        self.assertEqual(self.mutations, [])
        self.code("shared writer", **{"77": "Verified quoted commas"})
        self.approve()
        self.assertEqual(self.mutations, ["thread-77"])
        self.assertEqual(self.state["resolved"][0]["role"], "engineering")
        self.assertEqual(self.state["stage"], "ready")
        self.assertEqual(len(self.posts), 9)

    def test_WMX_13_partial_fix_and_followup_on_original_thread(self):
        self.code("empty")
        self.approval("behavior")
        self.approval("engineering")
        self.write("failure", verdict="request_changes", comments=[
            dict(path="csv.txt", line=1, side="RIGHT", body=body)
            for body in ("Include header", "Quote fields")])
        self.advance()
        self.code("header", **{"77": "Added header", "78": "Should be fine"})
        self.assertNotIn("Quote fields", self.brief("behavior"))
        self.assertIn("Should be fine", self.brief("failure"))
        self.assertEqual(self.mutations, [])
        self.approval("behavior")
        self.approval("engineering")
        self.write("failure", verdict="request_changes", comments=[], threads={
            "77": dict(action="resolve", body="The first row contains the header"),
            "78": dict(action="keep_open", body="Still fails on embedded commas")})
        self.advance()
        self.assertEqual(self.mutations, ["thread-77"])
        self.assertIn("first row", self.posts[-2]["body"])
        self.assertIn("embedded commas", self.answers[-1])
        self.assertIn("embedded commas", self.turns[-1][2])
        self.assertEqual([item["id"] for item in self.state["requests"]], [78])
        self.assertFalse(self.discussions[78]["isResolved"])
        self.assertEqual(len(self.discussions), 3)
        self.assertTrue(self.draft)
        self.state = json.loads((self.folder / "run.json").read_text())
        self.code("quoted header", **{"78": "Quoted commas"})
        self.approve()
        self.assertEqual(self.mutations, ["thread-77", "thread-78"])
        self.assertFalse(self.discussions[1]["isResolved"])
        self.assertEqual(self.state["stage"], "ready")

    def test_WMX_14_only_owner_can_decide_and_must_decide(self):
        self.code("empty")
        self.request_fix()
        self.code("header", **{"77": "Added header"})
        for behavior, failure, error in [
                ({}, {}, "failure thread decisions"),
                ({"77": dict(action="resolve", body="OK")}, {}, "behavior thread decisions"),
                ({}, {"77": dict(action="keep_open", body="Unfixed")}, "Inconsistent"),
                ({}, {"77": dict(action="resolve", body=" ")}, "empty text")]:
            self.write("behavior", verdict="approve", comments=[], threads=behavior)
            self.write("failure", verdict="approve", comments=[], threads=failure)
            with self.assertRaisesRegex(ValueError, error):
                self.advance()
        self.assertEqual(len(self.posts), 3)
        self.assertEqual(self.mutations, [])
        self.assertTrue(self.draft)

    def test_WMX_13_same_line_two_reviewers_and_external_reply(self):
        self.code("empty")
        self.approval("engineering")
        for role in ("behavior", "failure"):
            self.write(role, verdict="request_changes", comments=[
                dict(path="csv.txt", line=1, side="RIGHT", body="Include header")])
        self.advance()
        with patch.dict(self.discussions[78], latest=dict(nodes=[dict(id="human")])):
            with self.assertRaisesRegex(ValueError, "Thread changed"):
                self.code("header", **{"77": "Fixed behavior", "78": "Fixed regression"})
        self.assertEqual(self.answers, [])
        self.advance()
        self.assertIn("Fixed behavior", self.brief("behavior"))
        self.assertNotIn("Fixed regression", self.brief("behavior"))
        self.assertIn("Fixed regression", self.brief("failure"))
        self.assertNotIn("Fixed behavior", self.brief("failure"))
        self.approve()
        self.assertEqual([(c["role"], c["id"]) for c in self.state["resolved"]],
                         [("behavior", 77), ("failure", 78)])
        self.assertEqual(self.mutations, ["thread-77", "thread-78"])

    def test_WMX_15_remote_errors_and_unreviewed_replies(self):
        self.code("empty")
        self.request_fix()
        self.code("header", **{"77": "Added header"})
        target = self.discussions[77]
        for change, error in [
                (dict(viewerCanResolve=False), "Cannot resolve"),
                (dict(isResolved=True), "unexpectedly closed"),
                (dict(root=dict(nodes=[])), "Missing"),
                (dict(latest=dict(nodes=[dict(id="human")])), "changed since")]:
            with patch.dict(target, change), self.assertRaisesRegex(ValueError, error):
                self.approve()
        with patch.object(threads, "run", return_value='{"errors":[{"message":"denied"}]}'):
            with self.assertRaisesRegex(ValueError, "could not confirm"):
                self.approve()
        self.assertEqual(self.mutations, [])
        self.assertEqual(len(self.posts), 3)
        self.assertTrue(self.draft)
        self.approve()
        self.assertEqual(self.mutations, ["thread-77"])

    def test_WMX_15_failed_resolution_receipt_never_replays(self):
        self.code("empty")
        self.request_fix()
        self.code("header", **{"77": "Added header"})

        def unconfirmed(*args, data):
            result = self.thread_api(*args, data=data)
            if "resolveReviewThread" in data:
                return json.dumps(dict(data=dict(resolveReviewThread=dict(thread=None))))
            return result

        with patch.object(threads, "run", unconfirmed):
            with self.assertRaisesRegex(ValueError, "Unconfirmed resolution"):
                self.approve()
        self.state = json.loads((self.folder / "run.json").read_text())
        with self.assertRaisesRegex(ValueError, "unexpectedly closed|Already attempted"):
            self.advance()
        self.assertEqual(self.mutations, ["thread-77"])
        self.assertTrue(self.draft)

    def test_WMX_15_reopened_during_checks_and_after_ready(self):
        self.code("empty")
        self.request_fix()
        self.code("header", **{"77": "Added header"})
        self.checks = [dict(__typename="StatusContext", context="lint", state="PENDING",
                            description=None, targetUrl=None)]
        self.approve()
        self.assertEqual(self.state["stage"], "checks-2")
        self.checks = []
        with patch.dict(self.discussions[77], isResolved=False):
            with self.assertRaisesRegex(ValueError, "reopened"):
                self.advance()
        self.assertTrue(self.draft)
        self.advance()
        self.state = json.loads((self.folder / "run.json").read_text())
        self.discussions[77]["isResolved"] = False
        with self.assertRaisesRegex(ValueError, "reopened"):
            loop.inspect(self.state, False)
        self.assertEqual(self.mutations, ["thread-77"])

    def test_WMX_01_02_03_retry_and_handoff(self):
        self.assertEqual([r for r, _, _ in self.turns], ["coder"])
        self.assertIn(json.dumps(self.state["prompt"]), self.turns[0][2])
        self.code("empty")
        self.assertEqual(set(self.members), {"coder", "behavior", "failure", "engineering"})
        first = self.state["head"]
        self.request_fix()
        self.assertTrue(self.draft)
        self.assertIn("Include header", self.turns[-1][2])
        self.code("header", **{"77": "Added header"})
        self.assertIn("Added header", self.answers[0])
        self.assertIn("Added header", self.brief("failure"))
        last = self.state["head"]
        self.assertNotEqual(first, last)
        self.assertEqual([(r, h) for r, h, _ in self.turns[-3:]],
                         [("behavior", last), ("failure", last), ("engineering", last)])
        self.approve()
        self.assertEqual(self.mutations, ["thread-77"])
        self.assertFalse(self.discussions[1]["isResolved"])
        self.assertEqual([p["commit_id"] for p in self.posts], [first] * 3 + [last] * 3)
        self.assertEqual(self.state["approvals"],
                         {"behavior": "review-3", "failure": "review-4", "engineering": "review-5"})
        self.assertFalse(self.draft)
        self.assertEqual(self.state["stage"], "ready")
        self.assertTrue(self.state["url"].endswith("/pull/9"))
        self.assertEqual(self.git("rev-parse", "main"), self.base)

    def test_WMX_04_missing_and_stale_reviews(self):
        self.code("sample")
        self.write("behavior", verdict="approve", comments=[])
        with self.assertRaisesRegex(ValueError, "Missing"):
            self.advance()
        self.write("failure", verdict="approve", head=self.base, comments=[])
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.advance()
        self.write("failure", verdict="approve", comments=[])
        with self.assertRaisesRegex(ValueError, "Missing"):
            self.advance()
        self.approval("engineering")
        self.head_override = self.base
        with self.assertRaisesRegex(ValueError, "PR head changed"):
            self.advance()
        self.assertEqual(self.posts, [])
        self.assertTrue(self.draft)

    def test_WMX_04_missing_reply_or_inconsistent_decision(self):
        self.code("sample")
        self.write("behavior", verdict="request_changes", comments=[])
        with self.assertRaisesRegex(ValueError, "Inconsistent"):
            self.advance()
        self.request_fix()
        self.write("coder", title="No response", replies={})
        with self.assertRaisesRegex(ValueError, "reply per ID"):
            self.advance()
        self.assertTrue(self.draft)

    def test_WMX_04_withdrawn_approval_on_resume(self):
        self.code("sample")
        for role in team.REVIEWERS:
            self.approval(role)
        self.advance()
        saved = json.loads((self.folder / "run.json").read_text())
        loop.inspect(saved, False)
        self.posts[2]["body"] = "Withdrawn"
        with contextlib.redirect_stdout(io.StringIO()) as output:
            with self.assertRaisesRegex(ValueError, "approval changed"):
                loop.inspect(saved, False)
        self.assertEqual(output.getvalue(), "")

    def test_WMX_04_partial_review_is_not_replayed(self):
        self.code("sample")
        for role in team.REVIEWERS:
            self.approval(role)
        def lost_response(repo, path, **kwargs):
            response = self.api(repo, path, **kwargs)
            if path.endswith("/reviews"):
                raise RuntimeError("lost response")
            return response

        with patch.object(pull, "api", lost_response):
            with self.assertRaisesRegex(RuntimeError, "lost response"):
                self.advance()
        with self.assertRaisesRegex(ValueError, "Already attempted"):
            self.advance()
        self.assertEqual(len(self.posts), 1)
        self.assertTrue(self.draft)

    def test_WMX_05_combined_check_and_review_feedback(self):
        self.code("sample")
        self.checks = [
            dict(__typename="StatusContext", context="lint", state="SUCCESS",
                 targetUrl=None, description=None),
            dict(__typename="CheckRun", name="CSV tests", status="COMPLETED",
                 conclusion="FAILURE", detailsUrl="https://example.org/job/45", summary="Mismatch",
                 annotations=dict(nodes=[dict(path="csv.txt", location=dict(start=dict(line=1)),
                                              message="Expected header")])),
        ]
        self.request_fix()
        self.assertTrue(self.draft)
        role, original, brief = self.turns[-1]
        self.assertEqual(role, "coder")
        for detail in ("CSV tests", "FAILURE", "job/45", "Mismatch", "Expected header", "Include header"):
            self.assertIn(detail, brief)
        self.assertNotIn("lint", brief)
        self.write("coder", title="Unchanged", replies={"77": "No fix"})
        with self.assertRaisesRegex(ValueError, "failed checks"):
            self.advance()
        self.code("header", **{"77": "Added header"})
        self.checks[1]["conclusion"] = "SUCCESS"
        self.approve()
        self.assertEqual(self.state["checks"]["passed"], 2)
        self.assertEqual(self.state["stage"], "ready")
        self.assertEqual(len(self.posts), 6)
        self.assertEqual(len(self.answers), 1)
        self.assertEqual(set(self.checked_heads), {original, self.state["head"]})
        self.assertNotIn("Expected header", json.dumps([self.posts, self.answers]))

    def test_WMX_05_06_failure_after_approvals_returns_to_coder(self):
        self.code("sample")
        self.checks = [dict(__typename="StatusContext", context="integration", state="PENDING",
                            description="Server did not start", targetUrl="https://ci.example/1")]
        self.approve()
        self.assertEqual(self.state["stage"], "checks-1")
        self.assertTrue(self.draft)
        self.checks[0]["state"] = "ERROR"
        self.advance()
        self.assertEqual(self.turns[-1][0], "coder")
        self.assertIn("Server did not start", self.turns[-1][2])
        self.assertEqual(self.state["requests"], [])
        self.assertEqual(self.state["stage"], "code-2")
        self.assertEqual(len(self.posts), 3)
        self.assertTrue(self.draft)

    def test_WMX_06_pending_resume_without_reposting_reviews(self):
        self.code("sample")
        self.checks = [dict(__typename="CheckRun", name="test", status="IN_PROGRESS",
                            conclusion=None, detailsUrl=None, permalink="job")]
        self.approve()
        self.state = json.loads((self.folder / "run.json").read_text())
        self.advance()
        self.assertTrue(self.draft)
        self.assertEqual(self.state["checks"]["pending"], ["test"])
        self.checks = [dict(self.checks[0], status="COMPLETED", conclusion=outcome)
                       for outcome in ("SUCCESS", "SKIPPED", "NEUTRAL")]
        self.advance()
        self.assertFalse(self.draft)
        self.assertEqual(self.state["checks"]["skipped"], 2)
        self.assertEqual(len(self.posts), 3)
        self.assertEqual(len(self.turns), 4)

    def test_WMX_07_check_errors_and_late_failure(self):
        self.code("sample")
        with patch.object(checks, "run", return_value='{"errors":[{"message":"forbidden"}]}'):
            with self.assertRaisesRegex(ValueError, "errors reading"):
                self.approve()
        self.assertTrue(self.draft)
        self.state = json.loads((self.folder / "run.json").read_text())
        wrong = dict(data=dict(repository=dict(object=dict(oid=self.base, statusCheckRollup=None))))
        with patch.object(checks, "run", return_value=json.dumps(wrong)):
            with self.assertRaisesRegex(ValueError, "Cannot verify checks"):
                self.advance()
        self.assertTrue(self.draft)
        self.advance()
        self.assertEqual(len(self.posts), 3)
        self.assertFalse(self.draft)
        self.checks = [dict(__typename="CheckRun", name="rerun", status="COMPLETED",
                            conclusion="TIMED_OUT", detailsUrl="https://example.org/job/2")]
        with self.assertRaisesRegex(ValueError, "no longer clear"):
            loop.inspect(self.state, False)


class PlanFixture(LoopFixture):
    def setUp(self):
        super().setUp()
        self.state.update(root=str(self.root), change="add-export")
        self.coder = self.folder / "coder"
        self.path = Path("openspec/changes/add-export")
        self.source = self.root / self.path
        self.tasks = self.coder / self.path / "tasks.md"

    def create(self, team_state, action, branch, *args):
        self.assertEqual(action, "add")
        self.assertIn("--headless", args)
        self.git("worktree", "add", "-b", branch, self.coder, self.base)
        return json.dumps(dict(worktree_path=str(self.coder), handle=branch))

    def transfer(self):
        with patch.object(plan, "mux", self.create):
            plan.transfer(self.folder, self.state)
        branch = self.git("branch", "--show-current", cwd=self.coder)
        self.members["coder"] = dict(path=str(self.coder), pane="coder", branch=branch)
        loop.launch(self.folder, self.state)

    def stage_file(self, path, content):
        file = self.coder / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)
        self.git("add", path, cwd=self.coder)

    def csv_plan(self):
        self.spec = Path("specs/csv-export/spec.md")
        (self.source / self.spec).parent.mkdir(parents=True)
        (self.source / self.spec).write_text("""# Spec Delta

## Purpose

Export data as comma-separated tables including headers for empty reports.

## ADDED Requirements

### Requirement: Header
Export SHALL include the header.

#### Scenario: CSV-01 Empty table
- **WHEN** the table is empty
- **THEN** the file includes the header
""")
        (self.source / "proposal.md").write_text(
            "# CSV\n\n## Why\n\nShare reports.\n\n## What Changes\n\n- Add export.\n\n## Impact\n\nCSV.\n")
        (self.source / "design.md").write_text("# CSV design")
        (self.source / "tasks.md").write_text("- [ ] 1.1 Verify CSV-01\n")


class ResearchLoop(PlanFixture):
    question = ("# Does sharing help?\n\n## Purpose\n\nStop after seven cases.\n\n"
                "## Tasks\n\n- [ ] Measure startup.\n- [ ] Check references.\n")
    outcome = "\n## Outcome\n\n"
    reason = "No durable finding: The sample was inconclusive.\n"

    def setUp(self):
        super().setUp()
        starter = Path(__file__).resolve().parents[1] / "openspec"
        for folder in ("schemas", "presets"):
            shutil.copytree(starter / folder, self.root / "openspec" / folder)
        shutil.copy(starter / "config.yaml", self.root / "openspec")
        self.git("add", "openspec")
        self.git("commit", "-qm", "Install research schema")
        self.base = self.state["base_sha"] = self.git("rev-parse", "HEAD")
        template = (starter / "schemas/research/templates/tasks.md").read_text()
        self.proposal = self.question + "\n" + template[template.index("## Outcome"):]
        self.completed = self.question.replace("[ ]", "[x]") + self.outcome

    def start(self, preset="research"):
        team.run("openspec", "new", "change", self.state["change"], "--preset", preset, cwd=self.root)
        (self.source / "tasks.md").write_text(self.proposal)
        self.transfer()

    def test_WMX_32_review_and_archive_research(self):
        self.start()
        outcome = self.completed + "- `tests/startup`\ntests/isolation\n"
        self.stage_file(self.tasks, outcome)
        self.stage_file("knowledge/tests/startup.md", "# Startup")
        self.stage_file("knowledge/tests/isolation.md", "# Isolation")
        self.stage_file(self.path / "findings.md", "Saved six starts.")
        self.code("measurements")
        implementation = self.state["head"]
        self.assertIn("## Outcome", self.brief("coder"))
        for role in team.REVIEWERS:
            self.assertIn("findings.md", self.brief(role))
        self.approve()
        self.assertEqual(self.state["stage"], "archive-1")
        self.advance()
        archive = self.coder / self.state["archive"]
        self.assertEqual((archive / "tasks.md").read_text(), outcome)
        self.assertEqual((archive / "findings.md").read_text(), "Saved six starts.")
        self.assertTrue(self.draft)
        self.approve()
        self.assertEqual(self.state["stage"], "ready")
        for head in (implementation, self.state["head"]):
            self.assertIn(head, self.checked_heads)
            self.assertEqual(sum(post["commit_id"] == head for post in self.posts), 3)

    def test_WMX_33_no_durable_finding(self):
        self.proposal = self.question
        self.start()
        self.stage_file(self.tasks, self.completed + self.reason)
        self.code("measurements")
        self.assertEqual(self.state["stage"], "review-1")

    def test_WMX_33_34_review_task_stays_open_until_approval(self):
        self.state["review_tasks"] = plan.review_tasks([("2", "engineering", "Check references.")])
        self.start()
        pending = self.question.replace("[ ]", "[x]", 1) + self.outcome
        self.stage_file(self.tasks, pending)
        evidence = {"2": "Independent reference check only"}
        with self.assertRaisesRegex(ValueError, "Outcome"):
            self.code("measurements", task_evidence=evidence)
        self.stage_file(self.tasks, pending + self.reason)
        self.code("rechecked measurements", task_evidence=evidence)
        self.assertEqual(self.tasks.read_text(), pending + self.reason)
        self.approval("behavior")
        self.approval("failure")
        self.approval("engineering", task_evidence={"2": "Verified the sample size and conclusion."})
        self.advance()
        self.advance()
        archive = self.coder / self.state["archive"]
        self.assertEqual((archive / "tasks.md").read_text(), self.completed + self.reason)

    def test_WMX_34_protect_research_plan(self):
        self.start()
        valid = self.completed + self.reason
        for text, error in [
                (valid.replace("sharing", "caching"), "task definitions"),
                (valid.replace("seven", "two"), "task definitions"),
                (valid.replace("Measure startup", "Skip startup"), "task definitions"),
                (valid.replace("- [x] Measure startup.\n", ""), "task definitions"),
                (valid.replace("[x]", "[ ]", 1), "incomplete"),
                (self.completed.split("## Outcome")[0], "Outcome"),
                (self.completed, "Outcome"),
                (self.completed + "<!-- pending -->", "Outcome"),
                (self.completed + "No durable finding: <reason>", "Outcome"),
                (self.completed + "tests/missing", "Unknown research OKF"),
                (valid + self.outcome + self.reason, "Outcome"),
                (valid + "- [x] Add work.\n", "Outcome"),
                (valid + "## New section\n", "Outcome")]:
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, error):
                self.stage_file(self.tasks, text)
                self.code("measurements")
        self.assertNotIn("pull", self.state)

    def test_WMX_34_restrict_research_files(self):
        self.start()
        self.stage_file(self.tasks, self.completed + self.reason)
        findings = self.tasks.with_name("findings.md")
        findings.symlink_to("tasks.md")
        self.git("add", findings, cwd=self.coder)
        with self.assertRaisesRegex(ValueError, "regular non-executable.*findings"):
            self.code("measurements")
        findings.unlink()
        self.stage_file(findings, "Measured seven cases.")
        for path in ("notes.md", "nested/findings.md", "acceptance.jsonl", "../other/findings.md"):
            self.stage_file(self.path / path, "unexpected")
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "plan changed"):
                self.code("measurements")
            self.git("rm", str(self.path / path), cwd=self.coder)
        self.assertNotIn("pull", self.state)

    def test_WMX_34_42_nonstarter_maintenance_has_no_research_exception(self):
        self.start("maintenance")
        self.stage_file(self.tasks, self.completed + self.reason)
        with self.assertRaisesRegex(ValueError, "task definitions"):
            self.code("measurements")
        self.stage_file(self.tasks, self.proposal.replace("[ ]", "[x]"))
        self.stage_file(self.path / "findings.md", "unexpected")
        with self.assertRaisesRegex(ValueError, "plan changed"):
            self.code("measurements")
        self.assertNotIn("pull", self.state)


class StarterLoop(PlanFixture):
    impact = "Keep the completed CSV check. Rerun the suite before archive."

    def setUp(self):
        super().setUp()
        project = Path(__file__).resolve().parents[1]
        for folder in ("schemas", "presets", "skills"):
            shutil.copytree(project / "openspec" / folder, self.root / "openspec" / folder)
        for file in ("AGENTS.md", ".starter/agent-instructions.md", "openspec/acceptance.md",
                     "openspec/config.yaml", "openspec/workflow.py", "openspec/change_links.py",
                     "openspec/acceptance.py"):
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(project / file, self.root / file)
        (self.root / ".starter/check.py").write_text(
            "from pathlib import Path\nassert list(Path('openspec/changes/archive').glob('*-add-export/tasks.md'))\n")
        (self.root / ".gitignore").write_text("__pycache__/\n")
        self.git("add", ".")
        self.git("commit", "-qm", "Install Starter workflows")
        self.base = self.state["base_sha"] = self.git("rev-parse", "HEAD")
        self.log = self.tasks.with_name("workflow.jsonl")
        self.findings = self.tasks.with_name("findings.md")

    def start(self, preset="maintenance"):
        team.run(sys.executable, "openspec/workflow.py", "new", self.state["change"],
                 "--preset", preset, cwd=self.root)
        if preset == "behavioral":
            self.csv_plan()
            proposal = self.source / "proposal.md"
            proposal.write_text(proposal.read_text() + "Update AGENTS.md with the CSV check.\n")
        else:
            (self.source / "tasks.md").write_text("- [ ] Verify CSV and update AGENTS.md if needed.\n")
        self.transfer()
        done = self.tasks.read_text().replace("[ ]", "[x]")
        if preset == "research":
            done += "\n## Outcome\n\nNo durable finding: The sample was inconclusive.\n"
        self.stage_file(self.tasks, done)

    def workflow(self, action, *args):
        return team.run(sys.executable, "openspec/workflow.py", action, self.state["change"],
                        *args, cwd=self.coder)

    def review(self):
        argv = ["loop.py", "review-workflow", str(self.folder), "--by", "Test developer", "--note", self.impact]
        with patch.object(sys, "argv", argv), patch.object(Path, "cwd", return_value=self.root):
            loop.main()
        self.state = json.loads((self.folder / "run.json").read_text())
        self.members = self.state["team"]["members"]
        self.git("add", self.log, cwd=self.coder)

    def test_WMX_35_36_pause_and_resume_same_coder(self):
        self.start()
        baseline = self.log.read_bytes()
        self.assertIn("Never edit workflow.jsonl", self.brief("coder"))
        self.stage_file("AGENTS.md", "Check CSV headers.\n")
        with self.assertRaisesRegex(RuntimeError, "workflow changed.*AGENTS.md"):
            self.workflow("check")
        self.write("coder", blocked="Review AGENTS.md before resuming")
        with self.assertRaisesRegex(ValueError, "coder blocked"):
            self.advance()
        with self.assertRaisesRegex(RuntimeError, "workflow changed"):
            self.code("header")
        self.assertEqual(self.log.read_bytes(), baseline)
        self.assertNotIn("pull", self.state)
        self.review()
        self.workflow("check")
        self.assertEqual(self.state["stage"], "code-1")
        self.assertEqual(len(self.turns), 1)
        entry = json.loads(self.log.read_bytes()[len(baseline):])
        self.assertEqual((entry["by"], entry["note"]), ("Test developer", self.impact))
        self.code("rechecked")
        self.assertEqual(self.state["stage"], "review-1")
        for role in team.REVIEWERS:
            self.assertIn("Never edit workflow.jsonl", self.brief(role))

    def test_WMX_36_worker_cannot_supply_review(self):
        self.start("research")
        baseline = self.log.read_bytes()
        self.stage_file("AGENTS.md", "Verify CSV.\n")
        self.workflow("review", "--by", "Test developer", "--note", self.impact)
        self.workflow("check")
        self.git("add", self.log, cwd=self.coder)
        with self.assertRaisesRegex(ValueError, "Unconfirmed"):
            self.code("measurements")
        with self.assertRaisesRegex(ValueError, "Unconfirmed"):
            self.review()
        self.assertNotIn("pull", self.state)
        self.log.write_bytes(baseline)
        self.review()
        self.stage_file(self.findings, "Sample was inconclusive.\n")
        self.code("checked measurements")
        self.assertEqual(self.state["stage"], "review-1")

    def acceptance(self):
        team.run(sys.executable, "openspec/acceptance.py", "record", self.state["change"],
                 "passed", "CSV-01", "--by", "fixture", "--revision", "local", "--environment", "test",
                 "--method", "simulated", "--evidence", "Empty table has header", cwd=self.coder)
        self.git("add", self.tasks.with_name("acceptance.jsonl"), cwd=self.coder)

    def test_WMX_35_36_behavioral_stale_review_and_missing_check(self):
        self.start("behavioral")
        self.stage_file("AGENTS.md", "Check CSV.\n")
        self.review()
        self.acceptance()
        self.stage_file("AGENTS.md", "Check CSV twice.\n")
        with self.assertRaisesRegex(RuntimeError, "workflow changed"):
            self.code("header")
        self.review()
        script = self.coder / "openspec/workflow.py"
        script.rename(self.coder / "missing.py")
        self.git("add", "-A", cwd=self.coder)
        with self.assertRaisesRegex(ValueError, "Missing or linked"):
            self.code("header")
        self.assertNotIn("pull", self.state)
        (self.coder / "missing.py").rename(script)
        self.git("add", "-A", cwd=self.coder)
        self.code("rechecked")
        self.approve()
        script.unlink()
        with self.assertRaisesRegex(ValueError, "Inspect and commit"):
            self.advance()
        with self.assertRaisesRegex(ValueError, "Missing or linked openspec/workflow.py"):
            plan.archive_instructions(self.state)
        self.assertTrue(self.tasks.is_file())
        self.assertTrue(self.draft)

    def test_WMX_38_require_existing_baseline_and_regular_log(self):
        self.start()
        original = self.log.read_bytes()
        self.git("rm", self.log, cwd=self.coder)
        with self.assertRaisesRegex(ValueError, "regular non-executable"):
            self.code("header")
        for mode in ("linked", "executable", "empty", "truncated", "rewritten"):
            with self.subTest(mode=mode):
                if mode == "linked":
                    self.log.symlink_to("tasks.md")
                else:
                    self.log.write_bytes(dict(empty=b"", truncated=original[:-1],
                                              rewritten=b" " + original).get(mode, original))
                    if mode == "executable":
                        self.log.chmod(0o755)
                self.git("add", self.log, cwd=self.coder)
                with self.assertRaisesRegex(ValueError, "regular non-executable|history"):
                    self.code("header")
                self.log.unlink()
        self.log.write_bytes(original)
        self.git("add", self.log, cwd=self.coder)
        self.git("commit", "-qm", "restore baseline", cwd=self.coder)
        with patch.dict(self.state, proposal=self.base), self.assertRaisesRegex(ValueError, "workflow.jsonl"):
            plan.verify(self.state)
        self.assertNotIn("pull", self.state)

    def test_WMX_38_validate_each_record_before_matching_last_entry(self):
        self.start()
        original = self.log.read_bytes()
        self.stage_file("AGENTS.md", "Verify headers.\n")
        self.review()
        valid = self.log.read_bytes()[len(original):]
        entry = json.loads(valid)
        for field, value in (("by", " "), ("note", "\t"), ("at", "today"), ("inputs", []),
                             ("inputs", {}), ("inputs", {"file": "bad"}), ("by", None)):
            with self.subTest(field=field, value=value):
                bad = json.dumps({**entry, field: value}).encode() + b"\n"
                self.log.write_bytes(original + bad + valid)
                self.git("add", self.log, cwd=self.coder)
                with self.assertRaises(ValueError) as failure:
                    self.code("header")
                self.assertNotIn("Unconfirmed", str(failure.exception))
        for bad in (b"\n", b"{broken}\n", b"{}\n", b"[]\n", b"\xff\n"):
            with self.subTest(bad=bad):
                self.log.write_bytes(original + bad + valid)
                self.git("add", self.log, cwd=self.coder)
                with self.assertRaises(ValueError):
                    self.code("header")
        self.assertNotIn("pull", self.state)

    def test_WMX_36_37_38_history_across_revisions_and_reversal(self):
        self.start()
        original = self.log.read_bytes()
        self.stage_file("AGENTS.md", "Verify CSV.\n")
        self.review()
        first = self.log.read_bytes()
        self.code("header")
        self.request_fix()
        self.stage_file("AGENTS.md", "Verify CSV and quotes.\n")
        replies = {"77": "Added header"}
        with self.assertRaisesRegex(RuntimeError, "workflow changed"):
            self.code("updated", **replies)
        self.review()
        second = self.log.read_bytes()
        self.assertTrue(second.startswith(first))
        self.assertEqual(len(second.splitlines()), 3)
        self.code("rechecked", **replies)
        self.approve()
        loop.advance(self.folder, self.state, self.state["stage"], [])
        archive = self.state["head"]
        self.request_fix()
        self.assertTrue(self.state["reopened"])
        self.assertEqual(self.log.read_bytes(), second)
        for bad in (original + second[len(first):], first, second.replace(b"Test", b"Else", 1),
                    second.replace(b"\n", b"\r\n"), second + b"{}\n"):
            self.log.write_bytes(bad)
            self.git("add", self.log, cwd=self.coder)
            with self.subTest(bad=bad[-60:]), self.assertRaisesRegex(ValueError, "history|records"):
                self.code("fixed", **{"78": "Rechecked"})
        self.log.write_bytes(second)
        self.git("add", self.log, cwd=self.coder)
        other = self.path.parent / "other/workflow.jsonl"
        self.stage_file(other, second.decode())
        with self.assertRaisesRegex(ValueError, "plan changed"):
            self.code("fixed", **{"78": "Rechecked"})
        self.assertEqual(self.git("rev-parse", self.members["coder"]["branch"], cwd=self.remote), archive)
        self.git("rm", other, cwd=self.coder)
        self.stage_file("AGENTS.md", "Verify CSV, quotes and whitespace.\n")
        self.review()
        self.code("fixed", **{"78": "Rechecked"})
        self.assertEqual(self.state["stage"], "review-4")
        self.assertTrue(self.log.read_bytes().startswith(second))
        self.assertEqual(len(self.log.read_bytes().splitlines()), 4)

    def test_WMX_39_41_behavioral_evidence_through_handoff(self):
        self.start("behavioral")
        self.stage_file("AGENTS.md", "Check CSV headers.\n")
        self.review()
        self.stage_file(self.findings, "Empty CSV includes the header.\n")
        with self.assertRaisesRegex(RuntimeError, "CSV-01: missing"):
            self.code("header")
        self.assertNotIn("pull", self.state)
        self.acceptance()
        self.code("verified header")
        implementation = self.state["head"]
        evidence = {file.name: file.read_bytes() for file in
                    (self.findings, self.log, self.tasks.with_name("acceptance.jsonl"))}
        self.checks = [dict(__typename="StatusContext", context="csv", state="SUCCESS",
                            targetUrl=None, description=None)]
        self.approve()
        self.assertEqual(self.state["stage"], "archive-1")
        loop.advance(self.folder, self.state, "archive-1", [])
        self.assertTrue(self.draft)
        self.assertEqual(self.state["stage"], "review-2")
        archive = self.coder / self.state["archive"]
        for name, data in evidence.items():
            self.assertEqual((archive / name).read_bytes(), data)
        for role in ("coder", *team.REVIEWERS):
            self.assertIn("findings.md", self.brief(role))
        self.checks[0]["state"] = "PENDING"
        self.approve()
        self.assertEqual(self.state["stage"], "checks-2")
        self.assertTrue(self.draft)
        self.checks[0]["state"] = "SUCCESS"
        self.advance()
        self.assertEqual(self.state["stage"], "ready")
        self.assertFalse(self.draft)
        for head in (implementation, self.state["head"]):
            self.assertIn(head, self.checked_heads)
            self.assertEqual(sum(post["commit_id"] == head for post in self.posts), 3)

    def test_WMX_34_40_revise_maintenance_findings(self):
        self.start()
        baseline = self.log.read_bytes()
        done = self.tasks.read_text()
        self.stage_file(self.findings, "Measured startup.\n")
        self.stage_file(self.tasks, done + ResearchLoop.outcome + ResearchLoop.reason)
        with self.assertRaisesRegex(ValueError, "task definitions"):
            self.code("sample")
        self.stage_file(self.tasks, done)
        self.code("sample")
        first = self.state["head"]
        self.request_fix()
        self.stage_file(self.findings, "Measured startup with headers.\n")
        self.code("header", **{"77": "Added header and updated findings"})
        self.approve()
        self.assertEqual(self.state["stage"], "archive-2")
        self.assertEqual(self.log.read_bytes(), baseline)
        self.assertEqual(self.tasks.read_text(), done)
        self.assertEqual(self.checked_heads[-1], self.state["head"])
        self.assertIn(first, self.checked_heads)
        self.assertEqual(len(self.posts), 6)

    def test_WMX_34_41_findings_do_not_authorize_plan_edits(self):
        self.start("behavioral")
        self.stage_file(self.findings, "Measurements.\n")
        self.acceptance()
        for path, extra, error in [
                (self.tasks, "\n## Outcome\n\nNo durable finding: Small sample.\n", "task definitions"),
                (self.tasks, "Changed definition.\n", "task definitions"),
                (self.tasks.parent / "proposal.md", "Different proposal.", "plan changed"),
                (self.tasks.parent / self.spec, "Different requirement.", "plan changed"),
                (self.tasks.parent / "design.md", "Different design.", "plan changed"),
                (self.tasks.parent / "nested/findings.md", "Nested", "plan changed"),
                (self.tasks.parent.parent / "other/findings.md", "Other change", "plan changed")]:
            with self.subTest(path=path):
                original = path.read_text() if path.exists() else None
                self.stage_file(path, (original or "") + extra)
                with self.assertRaisesRegex(ValueError, error):
                    self.code("header")
                if original is None:
                    self.git("rm", path, cwd=self.coder)
                else:
                    self.stage_file(path, original)
        self.assertNotIn("pull", self.state)

    def test_WMX_41_findings_file_modes(self):
        self.start()
        self.findings.symlink_to("tasks.md")
        self.git("add", self.findings, cwd=self.coder)
        with self.assertRaisesRegex(ValueError, "regular non-executable"):
            self.code("header")
        self.findings.unlink()
        self.stage_file(self.findings, "Sample.\n")
        self.findings.chmod(0o755)
        self.git("add", "--chmod=+x", self.findings, cwd=self.coder)
        with self.assertRaisesRegex(ValueError, "regular non-executable"):
            self.code("header")
        self.assertNotIn("pull", self.state)
        self.findings.chmod(0o644)
        self.git("add", "--chmod=-x", self.findings, cwd=self.coder)
        self.code("verified")
        self.approve()
        os.link(self.findings, self.folder / "linked")
        with self.assertRaisesRegex(ValueError, "regular non-executable"):
            loop.advance(self.folder, self.state, "archive-1", [])
        self.assertTrue(self.tasks.is_file())
        self.assertTrue(self.draft)


class OpenSpecLoop(PlanFixture):
    def setUp(self):
        super().setUp()
        self.csv_plan()
        self.git("add", str(self.path / "proposal.md"))

    def implement(self):
        self.transfer()
        self.tasks.write_text("- [x] 1.1 Verify CSV-01\n")
        self.git("add", str(self.tasks), cwd=self.coder)
        self.code("header")
        self.approve()
        self.assertTrue(self.draft)
        self.assertEqual(self.state["stage"], "archive-1")

    clause = "Have a dedicated engineering reviewer trace success and failed acknowledgement through replay."
    mixed = ("- [ ] 1.1 Verify CSV-01\n"
             "- [ ] 1.2 Run editor regressions. Have a dedicated engineering reviewer\n"
             "  trace success and failed acknowledgement through replay. Check generated files.\n")
    tested = {"2": "Editor regression passed and generated files match"}
    trace = {"2": "Private trace of writer through receipt and replay in csv.txt"}

    def route(self):
        (self.source / "tasks.md").write_text(self.mixed)
        self.state["review_tasks"] = plan.review_tasks([("2", "engineering", self.clause)])
        self.transfer()
        self.tasks.write_text(self.mixed.replace("[ ]", "[x]", 1))
        self.git("add", self.tasks, cwd=self.coder)

    def reviewed(self):
        self.approval("behavior")
        self.approval("failure")
        self.approval("engineering", task_evidence=self.trace)
        self.advance()

    def test_WMX_21_23_24_mixed_task_and_private_review(self):
        self.route()
        self.assertIn("Do not delegate", self.brief("coder"))
        self.assertIn(self.clause, self.brief("coder"))
        self.code("header", task_evidence=self.tested)
        self.assertEqual(set(self.members), {"coder", "engineering", "behavior", "failure"})
        self.assertIn(self.clause, self.brief("engineering"))
        self.assertIn('"task_evidence": {"2"', self.brief("engineering"))
        self.assertNotIn('"task_evidence":', self.brief("failure"))
        self.approval("behavior")
        self.approval("failure")
        self.approval("engineering")
        with self.assertRaisesRegex(ValueError, "task_evidence from engineering"):
            self.advance()
        self.approval("behavior", task_evidence=self.trace)
        with self.assertRaisesRegex(ValueError, "task_evidence from behavior"):
            self.advance()
        self.approval("behavior")
        for evidence in ({"2": " "}, {"1": "wrong task"}):
            self.approval("engineering", task_evidence=evidence)
            with self.assertRaisesRegex(ValueError, "task_evidence"):
                self.advance()
        self.assertFalse(self.posts)
        self.checks = [dict(__typename="StatusContext", context="CI", state="PENDING", description=None, targetUrl=None)]
        self.reviewed()
        self.assertIn("[ ] 1.2", self.tasks.read_text())
        self.assertNotIn("Private trace", json.dumps(self.posts))
        self.state = json.loads((self.folder / "run.json").read_text())
        self.members = self.state["team"]["members"]
        self.checks.clear()
        with patch.dict(self.state["reviews"]["engineering"], task_evidence={}):
            with self.assertRaisesRegex(ValueError, "task_evidence"):
                self.advance()
        self.advance()
        self.assertEqual(self.state["stage"], "archive-1")
        completed = self.mixed.replace("[ ]", "[x]")
        self.assertEqual(self.tasks.read_text(), completed)
        self.assertEqual(self.git("diff", "--cached", "--name-only", cwd=self.coder),
                         str(self.path / "tasks.md"))
        self.tasks.write_text(completed + "unrelated edit\n")
        with self.assertRaisesRegex(ValueError, "worktree changed"):
            self.advance()
        self.tasks.write_text(completed)
        self.advance()
        self.assertEqual((self.coder / self.state["archive"] / "tasks.md").read_text(), completed)
        with self.assertRaisesRegex(ValueError, "task_evidence"):
            self.approve()
        self.approval("engineering", head=self.posts[2]["commit_id"], task_evidence=self.trace)
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.advance()
        self.assertTrue(self.draft)
        self.reviewed()
        self.assertEqual(self.state["stage"], "ready")

    def test_WMX_22_invalid_assignments_protect_source(self):
        pair = ("1", "engineering", "Verify CSV-01")
        for entries in ([pair, pair], [("1", "coder", "test")], [("1", "failure", " ")]):
            with self.assertRaises(ValueError):
                plan.review_tasks(entries)
        for key in ("1", "99"):
            self.state["review_tasks"] = plan.review_tasks([(key, "engineering", self.clause)])
            with self.assertRaisesRegex(ValueError, "review clause"):
                self.transfer()
        self.assertTrue((self.source / "tasks.md").exists())
        self.assertFalse(self.coder.exists())

    def test_WMX_22_protect_mixed_implementation(self):
        self.route()
        with self.assertRaisesRegex(ValueError, "task_evidence from coder"):
            self.code("header")
        self.write("coder", title="Export CSV", replies={}, task_evidence=self.tested)
        for content, reason in ((self.mixed, "incomplete"),
                                (self.mixed.replace("[ ]", "[x]"), "Expected open")):
            self.tasks.write_text(content)
            self.git("commit", "-am", "incorrect progress", cwd=self.coder)
            with self.assertRaisesRegex(ValueError, reason):
                self.advance()
        self.assertNotIn("pull", self.state)

    def test_WMX_25_reopen_task_after_late_ci_and_archive_feedback(self):
        self.route()
        self.stage_file(".starter/check.py", self.probe)
        self.stage_file("project.py", self.probe)
        self.code("header", task_evidence=self.tested)
        self.reviewed()
        self.checks = [dict(__typename="StatusContext", context="CI", state="ERROR",
                            description="Late failure", targetUrl=None)]
        self.advance()
        self.assertEqual(self.state["stage"], "code-2")
        self.assertIn("[ ] 1.2", self.tasks.read_text())
        self.assertFalse(self.git("status", "--porcelain", cwd=self.coder))
        self.checks.clear()
        self.code("new header", task_evidence=self.tested)
        self.reviewed()
        self.archive_cli("--project-check", json.dumps([sys.executable, "project.py"]))
        self.assertEqual([row[3] for row in self.check_log()], [".starter/check.py", "project.py"])
        self.approval("behavior")
        self.approval("engineering", task_evidence=self.trace)
        self.write("failure", verdict="request_changes", comments=[
            dict(path="csv.txt", line=1, side="RIGHT", body="Include header")])
        self.advance()
        self.assertIn("[ ] 1.2", self.tasks.read_text())
        self.assertIn(self.clause, self.brief("coder"))
        self.code("fixed", task_evidence=self.tested, **{"77": "Fixed"})
        with self.assertRaisesRegex(ValueError, "task_evidence"):
            self.approve()
        self.reviewed()
        self.assertNotIn("[ ]", self.tasks.read_text())
        with self.assertRaisesRegex(ValueError, "--project-check"):
            self.advance()

    def test_WMX_08_only_selected_files_move(self):
        with (self.root / ".git/info/exclude").open("a") as exclude:
            print("*.local", file=exclude)
        (self.source / "notes.local").write_text("private")
        other = self.source.parent / "another"
        other.mkdir()
        (other / "tasks.md").write_text("other plan")
        unrelated = self.root / "local.txt"
        unrelated.write_text("staged")
        self.git("add", "local.txt")
        unrelated.write_text("unstaged")
        self.transfer()
        self.assertEqual(self.git("rev-parse", "HEAD"), self.base)
        self.assertEqual(self.git("branch", "--show-current"), "main")
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "local.txt")
        self.assertEqual(self.git("show", ":local.txt"), "staged")
        self.assertEqual(unrelated.read_text(), "unstaged")
        self.assertEqual((other / "tasks.md").read_text(), "other plan")
        self.assertEqual(list(self.source.iterdir()), [self.source / "notes.local"])
        self.assertFalse((self.coder / self.path / "notes.local").exists())
        proposal = self.state["proposal"]
        self.assertEqual(self.git("rev-parse", proposal + "^"), self.base)
        self.assertEqual(self.turns[0][1], proposal)
        self.assertEqual(set(self.git("diff", "--name-only", self.base, proposal).splitlines()),
                         {str(self.path / p) for p in ("proposal.md", "tasks.md", "design.md", self.spec)})

    def test_WMX_09_conflicting_stages_symlinks_and_traversal(self):
        for unsafe in ("../unsafe", "archive", "-option", "a/b"):
            with self.assertRaises(ValueError):
                plan.change_path(unsafe)
        linked = self.source / "linked"
        linked.symlink_to(self.source / "tasks.md")
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            self.transfer()
        linked.unlink()
        (self.source / "proposal.md").write_text("uncommitted revision")
        with self.assertRaisesRegex(ValueError, "distinct staged"):
            self.transfer()
        self.assertEqual(self.turns, [])
        self.assertTrue(self.source.exists())

    def test_WMX_09_ignored_replacement_of_staged_deletion(self):
        private = self.source / "private.local"
        private.write_text("public")
        self.git("add", private)
        self.git("commit", "-qm", "previous draft", "--", private)
        self.base = self.state["base_sha"] = self.git("rev-parse", "HEAD")
        with (self.root / ".git/info/exclude").open("a") as exclude:
            print("*.local", file=exclude)
        self.git("rm", "--cached", private)
        private.write_text("private")
        with self.assertRaisesRegex(ValueError, "staged deletion"):
            self.transfer()
        self.assertEqual(private.read_text(), "private")
        self.assertFalse(self.coder.exists())

    def test_WMX_09_hidden_index_divergence(self):
        design = self.source / "design.md"
        self.git("add", design)
        self.git("update-index", "--assume-unchanged", design)
        design.write_text("private")
        with self.assertRaisesRegex(ValueError, "Staged content"):
            self.transfer()
        self.assertEqual(design.read_text(), "private")
        self.assertEqual(self.git("show", ":" + str(self.path / "design.md")), "# CSV design")
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=self.coder), self.base)

    def test_WMX_09_staged_executable_mode(self):
        design = self.source / "design.md"
        self.git("config", "core.filemode", "false")
        self.git("add", design)
        self.git("update-index", "--chmod=+x", design)
        with self.assertRaisesRegex(ValueError, "file modes"):
            self.transfer()
        self.assertTrue(self.git("ls-files", "--stage", design).startswith("100755"))
        self.assertTrue(design.exists())

    def test_WMX_09_commit_failure_preserves_source(self):
        with patch.object(plan, "commit", side_effect=RuntimeError("hook rejected")):
            with self.assertRaisesRegex(RuntimeError, "hook rejected"):
                self.transfer()
        self.assertTrue((self.source / "tasks.md").exists())
        self.assertEqual(self.git("diff", "--cached", "--name-only"), str(self.path / "proposal.md"))
        self.assertEqual(self.turns, [])

    def test_WMX_09_edit_during_transfer(self):
        commit = plan.commit

        def concurrent_edit(*args):
            head = commit(*args)
            (self.source / "tasks.md").write_text("concurrent edit")
            return head

        with patch.object(plan, "commit", concurrent_edit):
            with self.assertRaisesRegex(ValueError, "differs|changed"):
                self.transfer()
        self.assertEqual((self.source / "tasks.md").read_text(), "concurrent edit")
        self.assertTrue((self.source / "proposal.md").exists())
        self.assertEqual(self.turns, [])

    def test_WMX_10_incomplete_or_redefined_plan(self):
        self.transfer()
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.code("header")
        self.tasks.write_text("- [x] 1.1 Replace agreed task\n")
        self.git("commit", "-am", "rewrite", cwd=self.coder)
        with self.assertRaisesRegex(ValueError, "task definitions"):
            self.advance()
        (self.coder / self.path / self.spec).write_text("changed requirements")
        self.git("commit", "-am", "rewrite spec", cwd=self.coder)
        with self.assertRaisesRegex(ValueError, "plan changed"):
            self.advance()
        self.assertNotIn("pull", self.state)

    def test_WMX_34_42_nonstarter_behavioral_has_no_research_exception(self):
        self.transfer()
        done = "- [x] 1.1 Verify CSV-01\n"
        self.stage_file(self.tasks, done + "\n## Outcome\n\nNo durable finding: Inconclusive.\n")
        with self.assertRaisesRegex(ValueError, "task definitions"):
            self.code("header")
        self.stage_file(self.tasks, done)
        self.stage_file(self.path / "findings.md", "unexpected")
        with self.assertRaisesRegex(ValueError, "plan changed"):
            self.code("header")
        self.git("rm", self.path / "findings.md", cwd=self.coder)
        self.stage_file(self.path / "workflow.jsonl", "{}\n")
        with self.assertRaisesRegex(ValueError, "plan changed"):
            self.code("header")
        self.assertNotIn("pull", self.state)

    def test_WMX_10_acceptance_gate_and_other_changes(self):
        gate = self.root / "openspec/acceptance.py"
        gate.write_text("import sys\nif sys.argv[1] == 'check': sys.exit('missing evidence')\n")
        self.git("add", gate)
        self.git("commit", "-qm", "acceptance", "--", gate)
        self.base = self.state["base_sha"] = self.git("rev-parse", "HEAD")
        self.transfer()
        self.tasks.write_text("- [x] 1.1 Verify CSV-01\n")
        self.git("add", self.tasks, cwd=self.coder)
        with self.assertRaisesRegex(RuntimeError, "missing evidence"):
            self.code("header")
        other = self.tasks.parent.parent / "other/tasks.md"
        other.parent.mkdir()
        other.write_text("unrelated")
        self.git("add", other, cwd=self.coder)
        self.git("commit", "-qm", "unrelated", cwd=self.coder)
        with self.assertRaisesRegex(ValueError, "plan changed"):
            self.advance()
        self.assertNotIn("pull", self.state)

    probe = """import json, subprocess, sys
from pathlib import Path
assert list(Path('openspec/changes/archive').glob('*-add-export/tasks.md'))
assert Path('openspec/specs/csv-export/spec.md').is_file()
head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
with open('.workmux/checks', 'a') as log:
    print(json.dumps([head, str(Path.cwd()), sys.executable, *sys.argv]), file=log)
"""

    def check_log(self):
        path = self.coder / ".workmux/checks"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def archive_cli(self, *args):
        argv = ["loop.py", "advance", str(self.folder), self.state["stage"], *args]
        with patch.object(sys, "argv", argv), patch.object(Path, "cwd", return_value=self.root):
            loop.main()
        self.state = json.loads((self.folder / "run.json").read_text())
        self.members = self.state["team"]["members"]

    def test_WMX_26_30_v3_only(self):
        self.transfer()
        self.stage_file(".starter/check.py", self.probe)
        self.stage_file(self.tasks, "- [x] 1.1 Verify CSV-01\n")
        self.code("header")
        self.approve()
        before = self.state["head"]
        with self.assertRaisesRegex(ValueError, "--project-check"):
            self.advance()
        with self.assertRaisesRegex(ValueError, "Retired"):
            self.archive_cli("--project-check", '["python3", "./scripts/check.py"]')
        with contextlib.redirect_stderr(io.StringIO()):
            for args in (["--project-check", "broken"], ["--project-check", '["a"]', "--no-project-checks"]):
                with self.assertRaises(SystemExit):
                    self.archive_cli(*args)
        self.assertFalse((self.folder / "archive-1.started").exists())
        self.assertTrue(self.tasks.is_file())
        self.archive_cli("--no-project-checks")
        self.assertEqual(self.git("rev-parse", self.members["coder"]["branch"], cwd=self.remote),
                         self.state["head"])
        self.assertNotEqual(before, self.state["head"])
        self.assertTrue(self.draft)
        self.assertEqual(self.check_log(), [[before, str(self.coder), sys.executable, ".starter/check.py"]])
        with self.assertRaisesRegex(ValueError, "only at archive"):
            self.archive_cli("--no-project-checks")

    def test_WMX_26_invalid_commands(self):
        for value in ('[]', '{}', 'null', '[" "]', '[1]', '["a", false]', r'["a", "b\u0000"]'):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                loop.project_command(value)

    def test_WMX_31_nonstarter(self):
        self.transfer()
        self.stage_file(".copier-answers.yml", "_src_path: https://github.com/other/starter.git\n")
        self.stage_file("scripts/check.py", "raise SystemExit('legacy')\n")
        self.stage_file("project.py", self.probe)
        self.stage_file(self.tasks, "- [x] 1.1 Verify CSV-01\n")
        self.code("header")
        self.approve()
        literal = "$(exit 1); echo *"
        self.archive_cli("--project-check", json.dumps([sys.executable, "project.py", literal]))
        self.assertEqual(self.check_log()[0][-2:], ["project.py", literal])

    def test_WMX_27_11_check_order_and_review(self):
        self.route()
        self.stage_file(".starter/check.py", self.probe)
        self.stage_file("scripts/check.py", "raise SystemExit('legacy')\n")
        self.stage_file("project.py", self.probe)
        self.code("header", task_evidence=self.tested)
        self.reviewed()
        before = self.state["head"]
        pnpm = self.folder / "pnpm"
        pnpm.write_text("#!/bin/sh\nexec python3 project.py \"$@\"\n")
        pnpm.chmod(0o755)
        with patch.dict(os.environ, PATH=str(self.folder) + os.pathsep + os.environ["PATH"]):
            self.archive_cli("--project-check", '["pnpm","check"]',
                             "--project-check", json.dumps([sys.executable, "project.py", "last"]))
        log = self.check_log()
        self.assertEqual([row[0:2] for row in log], [[before, str(self.coder)]] * 3)
        self.assertEqual([row[3:] for row in log], [[".starter/check.py"], ["project.py", "check"],
                                                    ["project.py", "last"]])
        archived = self.state["head"]
        self.assertEqual(self.git("rev-parse", archived + "^"), before)
        self.assertTrue(self.draft)
        with self.assertRaisesRegex(ValueError, "task_evidence"):
            self.approve()
        self.reviewed()
        self.assertEqual([p["commit_id"] for p in self.posts], [before] * 3 + [archived] * 3)
        self.assertIn(archived, self.checked_heads)
        self.assertEqual(self.state["stage"], "ready")

    def assert_archive_stopped(self, reason, command, expected):
        self.code("header", task_evidence=self.tested)
        self.reviewed()
        head, tree = self.state["head"], self.state["completed_tree"]
        with self.assertRaisesRegex((ValueError, RuntimeError), reason):
            self.archive_cli("--project-check", json.dumps(command),
                             "--project-check", json.dumps([sys.executable, ".starter/check.py", "unexpected"]))
        self.assertEqual([row[3] for row in self.check_log()], expected)
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=self.coder), head)
        self.assertEqual(self.git("write-tree", cwd=self.coder), tree)
        self.assertEqual(self.git("rev-parse", self.members["coder"]["branch"], cwd=self.remote), head)
        self.assertTrue(self.draft)
        self.assertEqual(self.state["stage"], "archive-1")
        self.assertEqual(len(self.posts), 3)
        self.assertEqual((self.folder / "archive-1.started").exists(), bool(expected))
        self.assertEqual(self.tasks.exists(), not expected)
        if expected:
            self.assertTrue(list(self.coder.glob("openspec/changes/archive/*-add-export/tasks.md")))

    def test_WMX_28_missing_shared(self):
        self.route()
        self.stage_file(".copier-answers.yml", "_src_path: https://github.com/asutula/starter.git\n")
        self.stage_file("scripts/check.py", "raise SystemExit('legacy')\n")
        self.assert_archive_stopped("Restore.*.starter/check.py", ["missing-project-tool"], [])

    def test_WMX_28_markers(self):
        for marker in (".starter/agent-instructions.md", ".github/workflows/starter.yml"):
            path = self.root / marker
            path.parent.mkdir(parents=True)
            path.touch()
            with self.assertRaisesRegex(ValueError, "Restore"):
                plan.archive_checks(self.root, [])
            path.unlink()

    def test_WMX_28_failed_shared(self):
        self.route()
        self.stage_file(".starter/check.py", self.probe + "sys.exit(7)\n")
        self.assert_archive_stopped("starter/check.py.*failed", ["missing-project-tool"], [".starter/check.py"])

    def test_WMX_29_failed_project(self):
        self.route()
        self.stage_file(".starter/check.py", self.probe)
        self.stage_file("project.py", self.probe + "sys.exit(8)\n")
        self.assert_archive_stopped("project.py.*failed", [sys.executable, "project.py"],
                                    [".starter/check.py", "project.py"])

    def test_WMX_29_missing_project(self):
        self.route()
        self.stage_file(".starter/check.py", self.probe)
        self.assert_archive_stopped("missing-project-tool.*failed", ["missing-project-tool"], [".starter/check.py"])

    def test_WMX_29_project_timeout(self):
        self.route()
        self.stage_file(".starter/check.py", self.probe)

        def timeout(*args, **kwargs):
            if args[0] == "slow-check":
                raise subprocess.TimeoutExpired(args, kwargs["timeout"])
            return team.run(*args, **kwargs)

        with patch.object(plan, "run", timeout):
            self.assert_archive_stopped("slow-check.*timed out", ["slow-check"], [".starter/check.py"])

    def test_WMX_11_archive_and_verify_again(self):
        self.implement()
        before = self.state["head"]
        self.advance()
        archived = self.state["head"]
        self.assertEqual(self.git("rev-parse", archived + "^"), before)
        self.assertTrue((self.coder / self.state["archive"] / self.spec).is_file())
        self.assertTrue((self.coder / "openspec" / self.spec).is_file())
        self.assertEqual(self.state["stage"], "review-2")
        self.assertTrue(self.draft)
        self.approve()
        self.assertEqual(self.state["stage"], "ready")
        self.assertEqual([p["commit_id"] for p in self.posts], [before] * 3 + [archived] * 3)
        self.assertIn(archived, self.checked_heads)

    def test_WMX_12_new_checks_before_archive(self):
        self.implement()
        self.checks = [dict(__typename="StatusContext", context="integration", state="PENDING",
                            description="Server failure", targetUrl=None)]
        self.advance()
        self.assertEqual(self.state["stage"], "archive-1")
        self.checks[0]["state"] = "ERROR"
        self.advance()
        self.assertTrue(self.tasks.is_file())
        self.assertEqual(self.state["stage"], "code-2")
        self.assertIn("Server failure", self.turns[-1][2])
        self.assertEqual(len(self.posts), 3)

    def test_WMX_12_block_archive_and_reopen_on_feedback(self):
        self.implement()
        with patch.object(plan, "archive_instructions", side_effect=ValueError("lifecycle blocked")):
            with self.assertRaisesRegex(ValueError, "lifecycle blocked"):
                self.advance()
        self.assertTrue(self.tasks.is_file())
        self.assertTrue(self.draft)
        self.advance()
        self.request_fix()
        self.assertTrue(self.draft)
        self.assertTrue(self.tasks.is_file())
        self.assertFalse((self.coder / "openspec" / self.spec).exists())
        self.assertIn("Include header", self.turns[-1][2])
        self.code("fixed header", **{"77": "Updated header"})
        self.approve()
        self.assertTrue(self.state["stage"].startswith("archive-"))
        with patch.dict(self.discussions[77], isResolved=False):
            with self.assertRaisesRegex(ValueError, "reopened"):
                self.advance()
        self.assertTrue(self.tasks.is_file())
        self.advance()
        self.approve()
        self.assertEqual(self.state["stage"], "ready")
