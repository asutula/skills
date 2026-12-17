import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/rex-pr-loop/scripts"))
import run
from review import origin
from workspace import changed, check_plan, commit, git, prepare


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "source"
        self.root.mkdir()
        self.plan = Path("openspec/changes/example")
        (self.root / self.plan).mkdir(parents=True)
        git(self.root, "init", "-b", "main")
        git(self.root, "config", "user.email", "test@example.invalid")
        git(self.root, "config", "user.name", "Test")
        git(self.root, "config", "commit.gpgsign", "false")
        (self.root / "code").write_text("original")
        (self.root / self.plan / "tasks.md").write_text("plan")
        git(self.root, "add", ".")
        git(self.root, "commit", "-m", "start")
        self.head = git(self.root, "rev-parse", "HEAD")
        self.target = self.root.parent / "worker"

    def test_REX_01_committed(self):
        prepare(self.root, self.target, "feature", self.head, changed(self.root, self.plan))
        self.assertEqual((self.target / self.plan / "tasks.md").read_text(), "plan")
        self.assertFalse(changed(self.target))

    def test_REX_01_local(self):
        (self.root / "code").write_text("private edit")
        (self.root / self.plan / "tasks.md").write_text("updated")
        git(self.root, "add", ".")
        (self.root / self.plan / "new file").write_text("extra")
        (self.root / "unrelated").write_text("private")
        status = git(self.root, "status", "--porcelain")
        files = changed(self.root, self.plan)
        prepare(self.root, self.target, "feature", self.head, files)
        self.assertEqual((self.target / self.plan / "tasks.md").read_text(), "updated")
        self.assertEqual((self.target / self.plan / "new file").read_text(), "extra")
        self.assertEqual((self.target / "code").read_text(), "original")
        self.assertFalse((self.target / "unrelated").exists())
        with self.assertRaises(ValueError):
            commit(self.target, "feature", self.head, ["code"], "bad manifest")
        self.assertNotEqual(commit(self.target, "feature", self.head, files, "change"), self.head)
        self.assertEqual(git(self.root, "status", "--porcelain"), status)
        self.assertEqual(git(self.root, "rev-parse", "HEAD"), self.head)

    def test_REX_02_preview(self):
        with patch.object(Path, "cwd", return_value=self.root), \
                patch("run.check_plan", return_value={}), patch("run.prepare") as prepare_worker, \
                patch("builtins.print") as output:
            run.main(["example"])
            prepare_worker.assert_not_called()
            self.assertIn("Publication unavailable", output.call_args_list[0].args[0])

    def test_REX_02_unavailable(self):
        for state in ("blocked", "all_done"):
            info = dict(state=state, changeDir=str(self.root / self.plan))
            with patch("workspace.command", return_value=json.dumps(info)):
                with self.assertRaises(ValueError):
                    check_plan(self.root, "example")

    def test_REX_02_preview_partial_plan(self):
        git(self.root, "remote", "add", "origin", "git@github.com:owner/project.git")
        (self.root / "code").write_text("uncommitted feature")
        with patch.object(Path, "cwd", return_value=self.root), \
                patch("run.check_plan", return_value={"complete": 1}), \
                patch("builtins.print") as output:
            run.main(["example"])
        self.assertEqual(origin(self.root)[1], "owner/project")
        preview = json.loads(output.call_args_list[0].args[0])
        self.assertEqual(preview["excluded_edit_count"], 1)
        self.assertIn("excluded edits", output.call_args_list[1].args[0])
