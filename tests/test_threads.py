from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_findings import finding
from test_review import FakeHub, plan
from discussion import RESOLVE, THREADS
from review import Checklist, GitHub, coordinate


class ThreadHub(FakeHub):
    """REST comments and a separately paged GraphQL thread view."""
    def __init__(self, root):
        super().__init__(root)
        self.native = {}
        self.resolved = set()
        self.roots = {}
        self.pages = []

    def api(self, path, /, **payload):
        if path.startswith("/pulls/comments/"):
            return self.native[int(path.split("/")[-1])]
        if path == "/pulls/9/comments" or path.endswith("/replies"):
            number = len(self.native) + 10
            obj = dict(id=number, node_id=f"C{number}", html_url=f"{self.url}#discussion_r{number}",
                       **payload)
            if path.endswith("/replies"):
                parent = int(path.split("/")[-2])
                assert parent in self.roots and path == f"/pulls/9/comments/{parent}/replies"
                obj["in_reply_to_id"] = parent
                self.roots[parent].append(number)
            else:
                assert payload["commit_id"] == self.pushes[-1]
                obj["original_commit_id"] = payload["commit_id"]
                self.roots[number] = [number]
            self.native[number] = obj
            return obj
        return super().api(path, **payload)

    def graphql(self, query, **variables):
        if query == RESOLVE:
            node = variables["id"]
            assert node in {f"T{root}" for root in self.roots}
            if self.failure != "refused":
                self.resolved.add(node)
            return {"resolveReviewThread": {"thread": {"id": node, "isResolved": node in self.resolved}}}
        if query != THREADS:
            if self.failure == "still draft" and "markPullRequestReadyForReview" in query:
                self.promotions += 1
                return {"markPullRequestReadyForReview": {"pullRequest": {"id": "PR9", "isDraft": True}}}
            return super().graphql(query, **variables)
        assert variables["id"] == self.node
        self.pages.append(variables["after"])
        if not variables["after"]:
            page = dict(pageInfo=dict(hasNextPage=True, endCursor="next"), nodes=[
                dict(id="human", isResolved=False, comments=dict(nodes=[dict(id="outside")]))])
            return dict(node=dict(reviewThreads=page))
        assert variables["after"] == "next"
        threads = []
        for root, ids in self.roots.items():
            node = f"T{root}"
            comments = [dict(id=self.native[i]["node_id"], url=self.native[i]["html_url"],
                             body=self.native[i]["body"]) for i in ids]
            outdated = self.native[root]["original_commit_id"] != self.pushes[-1]
            closed = node in self.resolved
            if self.failure == "missing" and outdated:
                continue
            if self.failure == "human reply" and outdated:
                comments.append(dict(id="external", url="external", body="question"))
            if self.failure == "reopened" and self.promotions:
                closed = False
            if self.failure == "edited reply" and len(ids) > 1:
                comments[-1]["body"] = "replacement"
            origin = self.native[root]
            threads.append(dict(id=node, isOutdated=outdated, isResolved=closed, path=origin["path"],
                                subjectType=origin.get("subject_type", "line").upper(),
                                comments=dict(totalCount=len(comments), nodes=comments)))
        page = dict(pageInfo=dict(hasNextPage=False, endCursor=None), nodes=threads)
        return dict(node=dict(reviewThreads=page))


class SampleTurns:
    def __init__(self, root):
        self.root = root
        self.change = "example"
        self.session = "session:123"
        self.window = "window:abc"
        self.suffix = ""
        self.overview = self
        self.rows = []
        self.bad_answer = False

    def report(self, *args):
        self.rows.append(args)

    def start(self, role, number, previous, base, discussion):
        return number, discussion

    def finish(self, job):
        number, discussion = job
        replies = [dict(id=key, body="Addressed in code") for key, f in discussion.get("findings", {}).items()
                   if f["status"] == "open"]
        return dict(decision="ready", files=["file"], title="Implement", body="PR",
                    replies=[] if self.bad_answer else replies)

    def reviews(self, number, head, base, discussion):
        if number == 1:
            return dict(Spec=dict(decision="request_changes", replies=[], body="Review",
                                  findings=[finding("line", side="LEFT", last=2),
                                            finding("range", side="RIGHT", first=3, last=4)]),
                        Quality=dict(decision="request_changes", replies=[], body="Review",
                                     findings=[finding("file"), finding("pr", "")]))
        reviews = {}
        for role in ("Spec", "Quality"):
            replies = []
            for key, f in discussion["findings"].items():
                if role == f["owner"] and f["status"] == "open":
                    assert "Coder agent" in f["comments"][-1]["body"]
                    action = "keep_open" if number == 2 and key == "Spec-1-1" else "resolve"
                    replies.append(dict(id=key, action=action, body="Review evidence"))
            decision = "request_changes" if any(a["action"] == "keep_open" for a in replies) else "approve"
            reviews[role] = dict(decision=decision, findings=[], replies=replies, body="Review")
        return reviews


class ThreadTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "worktree"
        self.root.mkdir()
        self.hub = ThreadHub(self.root)
        self.turns = SampleTurns(self.root)
        self.output = io.StringIO()
        self.viewer = "/bin/tuicr"
        self.tabs = []

    def open_tab(self, *args, data, timeout):
        self.tabs.append((args, json.loads(data)))
        if self.viewer == "unavailable":
            raise RuntimeError("Rex unavailable")
        return b'{"window_id":"window:de","block_ids":["block:fe"]}'

    def run_rounds(self):
        with patch("view.command", side_effect=self.open_tab), patch("view.shutil.which", return_value=self.viewer), \
                patch("workspace.check_plan", return_value=plan()), \
                patch("review.origin", return_value=(self.hub.remote, self.hub.repo)), \
                patch("review.git", side_effect=self.hub.git), redirect_stdout(self.output), \
                patch("review.commit", side_effect=lambda root, branch, old, *args: old + "+"):
            coordinate(self.turns, "branch", "start", self.hub, 3, Checklist(self.root, "example"))

    def test_THR_01_THR_02_THR_03_THR_06_all_scopes(self):
        self.run_rounds()
        roots = self.hub.roots
        self.assertEqual(list(roots), [10, 11, 12])
        self.assertEqual(len(roots[10]), 5)
        self.assertIn("STILL OPEN", self.hub.native[roots[10][2]]["body"])
        self.assertEqual(self.hub.native[10]["side"], "LEFT")
        self.assertEqual(self.hub.native[11]["start_line"], 3)
        self.assertEqual(self.hub.native[11]["line"], 4)
        self.assertEqual(self.hub.native[12]["subject_type"], "file")
        self.assertEqual(self.hub.resolved, {"T10", "T11", "T12"})
        self.assertIn("next", self.hub.pages)
        state = json.loads((self.root.parent / "discussion.json").read_text())["findings"]
        self.assertTrue(state["Spec-1-1"]["outdated"])
        self.assertEqual({v["status"] for v in state.values()}, {"resolved"})
        root, answer, verdict = state["Quality-1-2"]["comments"]
        self.assertIn("PR-wide", root["body"])
        for reply in (answer, verdict):
            self.assertIn(root["link"], reply["body"])
        self.assertEqual(self.hub.promotions, 1)
        self.assertIn("ready_for_human_review", self.output.getvalue())
        self.assertIn(("Findings", "1 open · 3 resolved"), self.turns.rows)
        self.assertIn(("Findings", "0 open · 4 resolved"), self.turns.rows)

    def test_THR_04_coder_omission_before_push(self):
        self.turns.bad_answer = True
        with self.assertRaisesRegex(ValueError, "answer each"):
            self.run_rounds()
        self.assertEqual(len(self.hub.pushes), 1)
        self.assertTrue(self.hub.is_draft)

    def test_THR_05_external_reply(self):
        self.hub.failure = "human reply"
        with self.assertRaisesRegex(RuntimeError, "Discussion changed"):
            self.run_rounds()
        self.assertFalse(self.hub.resolved)

    def test_THR_05_missing_outdated(self):
        self.hub.failure = "missing"
        with self.assertRaisesRegex(RuntimeError, "Missing"):
            self.run_rounds()
        self.assertTrue(self.hub.is_draft)

    def test_THR_05_edited_reply(self):
        self.hub.failure = "edited reply"
        with self.assertRaisesRegex(RuntimeError, "Discussion changed"):
            self.run_rounds()
        self.assertFalse(self.hub.resolved)

    def test_THR_05_resolution_failed(self):
        self.hub.failure = "refused"
        with self.assertRaisesRegex(RuntimeError, "Could not resolve"):
            self.run_rounds()
        self.assertTrue(self.hub.is_draft)
        self.assertFalse(any(row[1].startswith("Resolved ·") for row in self.turns.rows))
        self.assertNotIn("RESOLVED", self.hub.native[self.hub.roots[11][-1]]["body"])

    def test_THR_06_failed_promotion(self):
        self.hub.failure = "still draft"
        with self.assertRaisesRegex(RuntimeError, "Could not mark"):
            self.run_rounds()
        self.assertEqual(self.hub.promotions, 1)
        self.assertNotIn("ready_for_human_review", self.output.getvalue())

    def test_THR_01_rest_path_and_body(self):
        anchor = dict(path="source file.py", side="RIGHT", line=8, start_line=4, start_side="RIGHT")
        with patch("review.command", return_value=b'{"id":1}') as gh:
            GitHub.api(self.hub, "/pulls/9/comments", body="hello", commit_id="head", **anchor)
        self.assertEqual(gh.call_args.args[5:], ("repos/owner/project/pulls/9/comments",
                                                 "--method", "POST", "--input", "-"))
        self.assertEqual(json.loads(gh.call_args.kwargs["data"]), dict(body="hello", commit_id="head", **anchor))

    def test_THR_05_reopened_after_promotion(self):
        self.hub.failure = "reopened"
        with self.assertRaisesRegex(RuntimeError, "unexpected resolution"):
            self.run_rounds()
        self.assertNotIn("ready_for_human_review", self.output.getvalue())

    def test_THR_05_graphql_partial_errors(self):
        with patch("review.command", return_value=b'{"data":{"node":{}},"errors":[{"message":"denied"}]}') as gh:
            with self.assertRaisesRegex(RuntimeError, "denied"):
                GitHub.graphql(self.hub, THREADS, id="PR9", after=None)
        self.assertEqual(json.loads(gh.call_args.kwargs["data"])["variables"], dict(id="PR9", after=None))

    def test_TAB_01_THR_07_viewer(self):
        self.run_rounds()
        self.assertEqual(len(self.tabs), 1)
        args, payload = self.tabs[0]
        self.assertEqual(args, (self.root.resolve(), "rex", "api", "call", "-s",
                                "session:123", "session.new_window", "-"))
        self.assertEqual(payload["window_label"], "PR #9")
        self.assertIs(payload["focus"], False)
        options = payload["layout"]["block"]["options"]
        self.assertEqual(options["command"], ["/bin/tuicr", "--no-update-check", "pr", self.hub.url])
        self.assertEqual(options["cwd"], str(self.root.resolve()))
        self.assertIs(options["login"], False)
        self.assertEqual(options["shell"], "none")

    def test_TAB_02_reopen(self):
        from view import show

        self.run_rounds()
        path = self.root.parent
        with patch("view.shutil.which", return_value=self.viewer), patch("view.command", side_effect=[
                b'{"blocks":[{"block_id":"block:fe"}]}', b'{"blocks":[]}',
                b'{"window_id":"window:be","block_ids":["block:ff"]}']) as rex:
            self.assertEqual(show(path), "block:fe")
            self.assertEqual(rex.call_count, 1)
            self.assertEqual(show(path), "block:ff")
            self.assertNotEqual(self.tabs[0][1]["idempotency_key"],
                                json.loads(rex.call_args.kwargs["data"])["idempotency_key"])
        self.assertEqual(json.loads((path / "view.json").read_text())["block"], "block:ff")
        (path / "view.json").write_text('{"session":"", "window":"", "url":"bad"}')
        with self.assertRaisesRegex(ValueError, "Invalid Rex target"):
            show(path)

    def test_TAB_03_missing_tuicr(self):
        self.viewer = None
        self.run_rounds()
        self.assertFalse(self.tabs)
        self.assertEqual(self.hub.promotions, 1)
        self.assertIn(("Pull request", self.hub.url), self.turns.rows)
        self.assertTrue(any("Install tuicr" in row[1] for row in self.turns.rows))

    def test_TAB_03_rex_error(self):
        self.viewer = "unavailable"
        self.run_rounds()
        self.assertEqual(len(self.tabs), 1)
        self.assertEqual(self.hub.promotions, 1)
        self.assertIn("ready_for_human_review", self.output.getvalue())
        self.assertTrue(any("Rex unavailable" in row[1] for row in self.turns.rows))
