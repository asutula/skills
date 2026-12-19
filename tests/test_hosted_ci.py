"""Hosted checks use real OpenSpec task locations and a simulated GitHub API."""

from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
from threading import Event
import unittest
from unittest.mock import Mock, patch

import test_workspace
from test_threads import SampleTurns, ThreadHub
import run
from hosted_ci import CHECKS, HostedCI
from review import coordinate
from workers import Blocked, instructions, result
from workspace import Checklist, changed, git


LOCAL = "3.1 Run local tests"
HOSTED = "3.2 [hosted-ci] Verify the PR checks"


class PlanFixture(unittest.TestCase):
    def setUp(self):
        fixture = test_workspace.WorkspaceTest()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        os.environ["OPENSPEC_TELEMETRY"] = "0"
        self.root = fixture.root
        change = self.root / fixture.plan
        self.path = change / "tasks.md"
        for name in ("proposal.md", "design.md", "specs/example/spec.md"):
            (change / name).parent.mkdir(parents=True, exist_ok=True)
            (change / name).write_text("# Example\n")
        self.path.write_text(f"- [ ] {LOCAL}\n- [ ] {HOSTED}\n")
        self.plan = Checklist(self.root, "example")


class PlanTest(PlanFixture):
    def test_HCI_01_preview_and_worker_contract(self):
        git(self.root, "remote", "add", "origin", "https://github.com/owner/project")
        with patch.object(Path, "cwd", return_value=self.root), patch("builtins.print") as output:
            run.main(["example", "--new-session"])
        self.assertEqual(json.loads(output.call_args_list[0].args[0])["hosted_ci"], [HOSTED])
        self.path.write_text(f"- [x] {LOCAL}\n- [ ] {HOSTED}\n")
        self.assertEqual(self.plan.verify("awaiting_ci")[1]["line"], 2)
        self.assertIn("awaiting_ci", instructions("Coder", "example", "sha", "base", {}))
        self.assertIn("[hosted-ci]", instructions("Spec", "example", "sha", "base", {}))

    def test_HCI_02_unfinished_relabelled_or_premature(self):
        for body in (f"- [ ] {LOCAL}\n- [ ] {HOSTED}", f"- [x] {LOCAL}\n- [x] {HOSTED}",
                     f"- [ ] {HOSTED}", f"- [ ] [hosted-ci] {LOCAL}\n- [ ] {HOSTED}",
                     f"- [x] {LOCAL}\n- [ ] {HOSTED} and deploy"):
            self.path.write_text(body + "\n")
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.plan.verify("awaiting_ci")
        with self.assertRaisesRegex(ValueError, "Expected coder decision"):
            self.plan.verify("ready")
        self.path.write_text(f"- [ ] {LOCAL} mentioning [hosted-ci] here\n")
        ordinary = Checklist(self.root, "example")
        with self.assertRaisesRegex(ValueError, "Expected coder decision"):
            ordinary.verify("awaiting_ci")
        with self.assertRaisesRegex(ValueError, "all_done"):
            ordinary.verify("ready")

    def test_HCI_02_worker_outcomes(self):
        path = self.root / "result.json"
        for decision, error in (("awaiting_ci", None), ("blocked", Blocked), ("unknown", ValueError)):
            path.write_text(json.dumps(dict(decision=decision, body="Evidence", title="Implement",
                                            files=["code"], replies=[])))
            if error:
                with self.assertRaises(error):
                    result("Coder", path)
            else:
                self.assertEqual(result("Coder", path)["decision"], decision)


JOB = "https://github.com/owner/project/actions/runs/129/job/456"


def check(name="tests", state="SUCCESS", required=True, key="1"):
    return dict(__typename="CheckRun", id=key, name=name, isRequired=required, detailsUrl=JOB,
                status="IN_PROGRESS" if state == "PENDING" else "COMPLETED", conclusion=state)


def classic(name="lint", state="SUCCESS", required=True):
    return dict(__typename="StatusContext", id="status", context=name, state=state, isRequired=required,
                targetUrl="https://ci.example/", description="Ran lint")


def checks(head="head", items=(), protection=(), rules=(), more=False, total=None):
    rule = dict(requiredStatusCheckContexts=protection) if protection else None
    nodes = [dict(type="REQUIRED_STATUS_CHECKS",
                  parameters=dict(requiredStatusChecks=[dict(context=name) for name in rules]))]
    ref = dict(refUpdateRule=rule, rules=dict(nodes=nodes, pageInfo=dict(hasNextPage=False)))
    contexts = dict(nodes=items, totalCount=len(items) if total is None else total,
                    pageInfo=dict(hasNextPage=more, endCursor="next" if more else None))
    rollup = dict(commit=dict(oid=head), contexts=contexts) if items else None
    return dict(node=dict(headRefOid=head, baseRefOid="base", baseRef=ref, statusCheckRollup=rollup))


class ChecksTest(unittest.TestCase):
    def setUp(self):
        self.hub = Mock(repo="owner/project", base_sha="base", url="pr", node="PR9")
        self.ci = HostedCI(self.hub, False, Mock())

    def test_HCI_03_unmarked_rules_and_pagination(self):
        self.hub.graphql.return_value = checks(items=[check(state="FAILURE", required=False)])
        self.assertEqual(self.ci.confirm("head"), 0)
        self.hub.graphql.side_effect = [
            checks(items=[check()], protection=["tests"], rules=["lint"], more=True, total=2),
            checks(items=[classic()], total=2)]
        self.assertEqual(self.ci.confirm("head"), 2)
        self.hub.graphql.assert_called_with(CHECKS, id="PR9", after="next")
        self.hub.graphql.side_effect = [checks(items=[classic()])]
        with self.assertRaisesRegex(RuntimeError, "tests"):
            self.ci.confirm("head")

    def test_HCI_03_HCI_04_required_missing_or_untrusted(self):
        for page in (checks(protection=["tests"]), checks(rules=["tests"]),
                     checks(items=[check(required=False)], protection=["tests"]),
                     checks(items=[classic(state="PENDING")]), checks(items=[check(state="PENDING")])):
            self.hub.graphql.return_value = page
            with self.subTest(page=page), self.assertRaisesRegex(RuntimeError, "timed out.*draft"):
                HostedCI(self.hub, False, Mock()).wait("head", 0, Event())
        self.hub.graphql.side_effect = RuntimeError("not authorized")
        with self.assertRaisesRegex(RuntimeError, "not authorized"):
            self.ci.confirm("head")

    def test_HCI_04_missing_rollup_and_duplicate_jobs(self):
        self.ci.marked = True
        self.hub.graphql.return_value = checks()
        with self.assertRaisesRegex(RuntimeError, "at least one"):
            self.ci.wait("head", 0, Event())
        first = check(required=False)
        self.hub.graphql.return_value = checks(items=[first, check(required=False, key="2")])
        self.assertEqual(self.ci.confirm("head"), 2)
        self.hub.graphql.return_value = checks("next", [first])
        with self.assertRaisesRegex(RuntimeError, "tests"):
            self.ci.confirm("next")

    def test_HCI_04_reject_stale_skipped_and_partial_results(self):
        stale = checks(items=[check()])
        stale["node"]["statusCheckRollup"]["commit"]["oid"] = "old"
        moved = checks()
        moved["node"]["baseRefOid"] = "moved"
        incomplete = checks()
        incomplete["node"]["baseRef"]["rules"]["pageInfo"]["hasNextPage"] = True
        for page in (checks("old"), stale, moved, incomplete, checks(items=[check()], total=2),
                     checks(items=[check(required=None)]), checks(items=[check(state="SKIPPED")]),
                     checks(items=[classic(state="ERROR")]), checks(items=[check(state="NEUTRAL")])):
            self.hub.graphql.return_value = page
            with self.subTest(page=page), self.assertRaises(RuntimeError):
                self.ci.confirm("head")

    def test_HCI_05_pending_then_failure_and_limited_diagnostics(self):
        stop = Mock()
        stop.is_set.return_value = False
        self.hub.graphql.side_effect = [checks(items=[check(state="PENDING")]),
                                        checks(items=[check(state="FAILURE"), classic(state="ERROR")])]
        result = self.ci.wait("head", float("inf"), stop)
        stop.wait.assert_called_once()
        with patch("hosted_ci.command", return_value=b"x" * 4000) as read:
            failures = self.ci.diagnostics(result.failures)
        self.assertEqual(len(failures[0]["log_tail"]), 3000)
        self.assertEqual(failures[1]["description"], "Ran lint")
        read.assert_called_once_with(self.hub.root, "gh", "run", "view", "--repo",
                                     "github.com/owner/project", "--job", "456", "--log-failed", timeout=30)
        with patch("hosted_ci.command", side_effect=RuntimeError("no logs")) as read:
            self.ci.diagnostics([dict(failures[0], link=JOB.replace("owner", "other")), failures[0]])
        read.assert_called_once()


class RoundTest(PlanFixture):
    def setUp(self):
        super().setUp()
        git(self.root, "branch", "-m", "branch")
        self.head = git(self.root, "rev-parse", "HEAD")
        self.hub = ThreadHub(self.root)
        self.turns = SampleTurns(self.root)
        self.output = io.StringIO()
        self.coder_contexts = []
        self.reviewed = []
        self.failed_pushes = set()
        self.pending = False
        self.feedback = False
        self.monitor = Event()
        self.after_ready = "SUCCESS"
        self.change_code = True

    def execute(self, rounds=4):
        graphql = self.hub.graphql
        finish, reviews = self.turns.finish, self.turns.reviews

        def query(operation, **variables):
            if operation != CHECKS:
                return graphql(operation, **variables)
            state = "FAILURE" if len(self.hub.pushes) in self.failed_pushes else "SUCCESS"
            if self.pending:
                state = "PENDING"
            self.monitor.set()
            return checks(self.hub.remote_head, [check(state=self.after_ready if self.hub.promotions else state)])

        def code(job):
            number, discussion = job
            self.coder_contexts.append(discussion.copy())
            if not number:
                text = self.path.read_text()
                self.path.write_text(text.replace(f"[ ] {LOCAL}", f"[x] {LOCAL}"))
            if not number or self.change_code:
                (self.root / "code").write_text(f"revision {number}")
            answer = finish(job)
            answer["decision"] = "awaiting_ci" if self.plan.pending else "ready"
            answer["files"] = sorted(changed(self.root))
            return answer

        def review(number, head, base, discussion):
            self.assertTrue(self.monitor.wait(3), "CI did not start alongside review")
            self.assertEqual(git(self.root, "rev-parse", "HEAD"), head)
            self.assertEqual(self.hub.remote_head, head)
            self.reviewed.append((head, self.path.read_text()))
            return reviews(1 if self.feedback and number == 1 else 3, head, base, discussion)

        def start(*args):
            self.monitor.clear()
            return self.hub.git(*args)

        with patch.object(self.hub, "graphql", side_effect=query), \
                patch.object(self.turns, "finish", side_effect=code), \
                patch.object(self.turns, "reviews", side_effect=review), \
                patch("review.offer"), patch("review.git", side_effect=start), \
                patch("review.origin", return_value=(self.hub.remote, self.hub.repo)), \
                patch("hosted_ci.command", return_value=b"private failure tail"), redirect_stdout(self.output):
            coordinate(self.turns, "branch", self.head, self.hub, rounds, self.plan,
                       ci_timeout=0 if self.pending else 1800)

    def test_HCI_04_timeout_keeps_feedback_without_signoffs(self):
        self.feedback = self.pending = True
        with self.assertRaisesRegex(RuntimeError, "Hosted CI timed out"):
            self.execute()
        self.assertEqual(len(self.hub.roots), 3)
        self.assertEqual(len(self.hub.comments), 1)
        self.assertNotIn("APPROVE", self.hub.comments[0]["body"])
        self.assertEqual(self.hub.promotions, 0)
        self.assertIn(f"[ ] {HOSTED}", self.path.read_text())

    def test_HCI_01_HCI_05_HCI_06_combined_review_and_ci(self):
        self.failed_pushes = {1, 3}
        self.feedback = True
        self.execute()
        self.assertEqual(len(self.coder_contexts), 3)
        for context in self.coder_contexts[1:]:
            self.assertEqual(context["ci_failures"][0]["link"], JOB)
            self.assertEqual(context["ci_failures"][0]["log_tail"], "private failure tail")
        self.assertEqual(len(self.coder_contexts[1]["findings"]), 4)
        self.assertEqual(self.hub.resolved, {"T10", "T11", "T12"})
        self.assertEqual(len(self.hub.pushes), 4)
        self.assertEqual([head for head, _ in self.reviewed], self.hub.pushes)
        first, fixed, evidence, final = self.hub.pushes
        for _, text in self.reviewed[:2]:
            self.assertIn(f"[ ] {HOSTED}", text)
        for _, text in self.reviewed[2:]:
            self.assertIn(f"[x] {HOSTED}", text)
            self.assertIn(f"checks?sha={fixed}", text)
            self.assertEqual(text.count("Hosted CI passed"), 1)
        self.assertEqual(git(self.root, "diff", "--name-only", fixed, evidence),
                         "openspec/changes/example/tasks.md")
        self.assertEqual(self.hub.promotions, 1)
        self.assertIn(f"checks?sha={final}", self.output.getvalue())
        approvals = [c["body"] for c in self.hub.comments if "APPROVE" in c["body"]]
        self.assertEqual(len(approvals), 2)
        self.assertTrue(all(final in body for body in approvals))
        self.assertTrue(any(row[0] == "Hosted CI" and "Failed" in row[1] for row in self.turns.rows))
        for channel in (self.hub.comments, self.turns.rows, self.output.getvalue()):
            self.assertNotIn("private failure tail", str(channel))

    def test_HCI_03_unmarked_check_failure_requires_revision(self):
        self.path.write_text(f"- [ ] {LOCAL}\n")
        self.plan = Checklist(self.root, "example")
        self.failed_pushes = {1}
        self.change_code = False
        with self.assertRaisesRegex(ValueError, "new revision"):
            self.execute()
        self.assertEqual(len(self.hub.pushes), 1)
        self.assertIn("ci_failures", self.coder_contexts[1])
        self.assertEqual(self.hub.promotions, 0)

    def test_HCI_02_plan_changed_before_first_push(self):
        self.path.write_text(f"- [ ] {LOCAL}\n- [ ] [hosted-ci] New task\n")
        with self.assertRaisesRegex(ValueError, "tasks changed"):
            self.execute()
        self.assertFalse(self.hub.pushes)

    def test_HCI_06_multiple_tasks_one_evidence_revision(self):
        self.path.write_text(self.path.read_text() + "- [ ] [hosted-ci] Verify all builds\n")
        self.plan = Checklist(self.root, "example")
        self.execute(rounds=2)
        self.assertEqual(len(self.hub.pushes), 2)
        self.assertEqual(self.path.read_text().count("[x]"), 3)
        self.assertEqual(self.path.read_text().count("Hosted CI passed"), 1)
        self.assertIn("ready_for_human_review", self.output.getvalue())

    def test_HCI_07_no_budget_for_evidence(self):
        with self.assertRaisesRegex(RuntimeError, "limit reached"):
            self.execute(rounds=1)
        self.assertEqual(self.hub.promotions, 0)
        self.assertEqual(len(self.hub.pushes), 1)
        self.assertIn(f"[ ] {HOSTED}", self.path.read_text())

    def test_HCI_07_reopened_task(self):
        def reopen():
            text = self.path.read_text().replace(f"[x] {LOCAL}", f"[ ] {LOCAL}")
            self.path.write_text(text)
        with patch.object(self.hub, "ready", side_effect=reopen), self.assertRaisesRegex(ValueError, "all_done"):
            self.execute()
        self.assertNotIn("ready_for_human_review", self.output.getvalue())

    def test_HCI_07_invalidated_during_promotion(self):
        self.after_ready = "PENDING"
        with self.assertRaisesRegex(RuntimeError, "Hosted CI changed"):
            self.execute()
        self.assertEqual(self.hub.promotions, 1)
        self.assertNotIn("ready_for_human_review", self.output.getvalue())
