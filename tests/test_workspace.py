import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/rex-pr-loop/scripts"))
import run
from review import GitHub, origin
from workspace import changed, check_plan, commit, git, prepare


SESSION = "session:01a286a7-eba0-796e-a84e-123456789abc"


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        config = patch.dict(os.environ, env, clear=True, GIT_CONFIG_NOSYSTEM="1",
                            GIT_CONFIG_GLOBAL=os.devnull)
        config.start()
        self.addCleanup(config.stop)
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

    def staged_index(self):
        (self.root / "code").write_text("staged by operator")
        git(self.root, "add", "code")
        index = self.root / ".git/index"
        return index, index.read_bytes()

    def test_fixture_preserves_caller_index(self):
        index, original = self.staged_index()
        with patch.dict(os.environ, GIT_INDEX_FILE=str(index)):
            fixture = WorkspaceTest()
            try:
                fixture.setUp()
                self.assertEqual(index.read_bytes(), original)
                self.assertNotIn("GIT_INDEX_FILE", os.environ)
            finally:
                fixture.doCleanups()
            self.assertEqual(os.environ["GIT_INDEX_FILE"], str(index))

    def test_REX_01_inherited_index(self):
        index, original = self.staged_index()
        with patch.dict(os.environ, GIT_INDEX_FILE=str(index)):
            prepare(self.root, self.target, "feature", self.head, set())
            self.assertFalse(changed(self.target))
            (self.target / "code").write_text("worker edit")
            commit(self.target, "feature", self.head, ["code"], "change")
        self.assertEqual(index.read_bytes(), original)
        self.assertEqual(git(self.target, "show", "HEAD:code"), "worker edit")
        self.assertFalse(changed(self.target))

    def test_REX_01_inherited_repository_paths(self):
        prepare(self.root, self.target, "feature", self.head, set())
        with patch.dict(os.environ, GIT_DIR=str(self.root / ".git"), GIT_WORK_TREE=str(self.root),
                        GIT_COMMON_DIR=str(self.root / ".git"), GIT_OBJECT_DIRECTORY=str(self.root)):
            self.assertEqual(git(self.target, "rev-parse", "--show-toplevel"), str(self.target))
            self.assertEqual(git(self.target, "branch", "--show-current"), "feature")
            self.assertEqual(git(self.target, "rev-parse", "HEAD^{commit}"), self.head)

    def test_REX_01_committed(self):
        prepare(self.root, self.target, "feature", self.head, changed(self.root, self.plan))
        self.assertEqual((self.target / self.plan / "tasks.md").read_text(), "plan")
        self.assertFalse(changed(self.target))

    def test_REX_01_fetch_preserves_operator_state(self):
        fetch_head = self.root / ".git/FETCH_HEAD"
        original = b"previous fetch result\n"
        fetch_head.write_bytes(original)
        metadata = dict(full_name="owner/project", permissions={"push": True})
        with patch("review.origin", return_value=(str(self.root), "owner/project")), \
                patch.object(GitHub, "api", return_value=metadata), patch("builtins.print"):
            hub = GitHub(self.root, "main")
        self.assertEqual(hub.base_sha, self.head)
        self.assertEqual(fetch_head.read_bytes(), original)
        self.assertEqual(git(self.root, "for-each-ref", "--format=%(refname)"), "refs/heads/main")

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

    def run_offline(self, *args, complete=0):
        with patch.object(Path, "cwd", return_value=self.root), \
                patch("workspace.check_plan", return_value={"progress": {"complete": complete}, "tasks": []}), \
                patch("run.shutil.which", return_value="installed") as lookup, \
                patch("run.GitHub", side_effect=AssertionError("Unexpected GitHub access")), \
                patch("run.prepare", side_effect=AssertionError("Unexpected worktree")), \
                patch("run.run_loop", side_effect=AssertionError("Unexpected workers")), \
                patch("builtins.print") as output:
            run.main(["example", *args])
            if "--publish" not in args:
                lookup.assert_not_called()
        return [call.args[0] for call in output.call_args_list]

    def assert_publication_unavailable(self, error, reason):
        output = self.run_offline()
        self.assertIn("Publication unavailable", output[0])
        self.assertRegex(output[0], reason)
        self.assertIsNone(json.loads(output[1])["github"])
        with self.assertRaisesRegex(error, reason):
            self.run_offline("--publish")

    def test_REX_02_REX_07_missing_origin(self):
        self.assert_publication_unavailable(RuntimeError, "git remote exited")

    def test_REX_02_REX_07_unsupported_push_url(self):
        git(self.root, "remote", "add", "origin", "https://github.com/owner/project.git")
        git(self.root, "remote", "set-url", "--push", "origin",
            "https://example.invalid/owner/project.git")
        self.assert_publication_unavailable(ValueError, "HTTPS or SSH push URL for origin")

    def test_REX_02_REX_07_chained_url_rewrite(self):
        git(self.root, "remote", "add", "origin", "project:owner/project.git")
        git(self.root, "config", "url.https://github.com/.insteadOf", "project:")
        git(self.root, "config", "url.https://example.invalid/mirror/.insteadOf",
            "https://github.com/")
        self.assertEqual(git(self.root, "remote", "get-url", "--push", "origin"),
                         "https://github.com/owner/project.git")
        self.assert_publication_unavailable(ValueError, "rewrite")

    def test_REX_02_https_origin(self):
        git(self.root, "remote", "add", "origin", "https://github.com/owner/project.git")
        output = self.run_offline()
        self.assertEqual(json.loads(output[0])["github"], "owner/project")

    def test_SES_02_SES_04_preview_without_rex(self):
        git(self.root, "remote", "add", "origin", "https://github.com/owner/project.git")
        with patch.dict(os.environ, REX_BLOCK="unrelated", REX_SESSION=SESSION), \
                patch("placement.command", side_effect=AssertionError("Unexpected Rex call")):
            for args, expected in [((), "new"), (("--new-session",), "new"),
                                   (("--session", SESSION), SESSION)]:
                self.assertEqual(json.loads(self.run_offline(*args)[0])["rex_session"], expected)

    def test_SES_03_invalid_session_stops_before_publication(self):
        git(self.root, "remote", "add", "origin", "https://github.com/owner/project.git")
        with patch("placement.command", return_value=b'{"session_id":"different"}') as rex:
            with self.assertRaisesRegex(ValueError, "did not confirm"):
                self.run_offline("--publish", "--session", SESSION)
            rex.assert_called_once_with(self.root, "rex", "window", "ls", "-s", SESSION, "--json")
            rex.side_effect = RuntimeError("session not found")
            with self.assertRaisesRegex(RuntimeError, "session not found"):
                self.run_offline("--publish", "--session", SESSION)
        with patch("sys.stderr"):
            for args in [("--session", ""), ("--session", "session:abc"),
                         ("--session", SESSION, "--new-session")]:
                with self.assertRaises(SystemExit):
                    self.run_offline("--publish", *args)

    @unittest.skipIf(sys.version_info < (3, 11), "TOML needs Python 3.11")
    def test_TEAM_01_TEAM_02_offline_selections(self):
        git(self.root, "remote", "add", "origin", "https://github.com/owner/project.git")
        path = self.root / "team.toml"
        self.assertEqual(json.loads(self.run_offline()[0])["team"],
                         {role: {"agent": "codex"} for role in ("Coder", "Spec", "Quality")})
        path.write_text('[coder]\nagent="codex"\nmodel="example"\nreasoning="high"\n'
                        '[reviewers.spec]\nagent="codex"\nreasoning="medium"\n'
                        '[reviewers.quality]\nagent="claude"\nmodel="sonnet"\n')
        with patch("run.check_session", side_effect=AssertionError("Unexpected Rex access")):
            preview = json.loads(self.run_offline("--team", str(path))[0])
        self.assertEqual(preview["team"], {
            "Coder": {"agent": "codex", "model": "example", "reasoning": "high"},
            "Spec": {"agent": "codex", "reasoning": "medium"},
            "Quality": {"agent": "claude", "model": "sonnet"},
        })
        path.write_text('[coder]\nagent="opencode"\nmodel="provider/model#custom"\n'
                        '[reviewers.spec]\nagent="pi"\nmodel="name:high"')
        self.assertEqual(json.loads(self.run_offline("--team", str(path))[0])["team"], {
            "Coder": {"agent": "opencode", "model": "provider/model#custom"},
            "Spec": {"agent": "pi", "model": "name:high"},
            "Quality": {"agent": "codex"},
        })

    @unittest.skipIf(sys.version_info < (3, 11), "TOML needs Python 3.11")
    def test_TEAM_03_TEAM_04_reject_before_side_effects(self):
        path = self.root / "team.toml"
        invalid = [
            ('[coder]\nreasoning="high"', "Coder agent"),
            ('[reviewers.spec]\nagent="pi"\neffort="high"', "Spec setting .*effort"),
            ('[reviewers.spec]\nagent="codex"\nmodel="-x"', "Spec model"),
            ('[coder]\nagent="claude"\nreasoning="off"', "Coder reasoning.*claude"),
            ('[reviewers.quality]\nagent="pi"\nreasoning="auto"', "Quality reasoning.*pi"),
            ('[coder]\nagent="opencode"\nreasoning="high"', "Coder reasoning.*provider/model"),
            ('[coder]\nagent="opencode"\nmodel="provider/id"\nreasoning="x#y"', "Coder reasoning.*#variant"),
        ]
        for value in (True, 1, [], "", " ", "hi gh", "\t", "a\nb", "a\x00b", "--auto", "-c"):
            invalid.append(('[reviewers.quality]\nagent="codex"\nreasoning=' + json.dumps(value),
                            "Quality reasoning"))
        for model in ("id", "/id", "provider/", "p//m", "p/id#low"):
            invalid.append((f'[reviewers.spec]\nagent="opencode"\nmodel="{model}"\nreasoning="high"',
                            "Spec reasoning.*(provider/model|#variant)"))
        for suffix in ("off", "high", "max"):
            invalid.append((f'[coder]\nagent="pi"\nmodel="provider/m:{suffix}"\nreasoning="high"',
                            "Coder reasoning.*suffix"))
        with patch("run.git", side_effect=AssertionError("Unexpected preflight")), \
                patch("run.check_session", side_effect=AssertionError("Unexpected Rex access")):
            for config, reason in invalid:
                path.write_text(config)
                for flags in ((), ("--publish",)):
                    with self.subTest(config=config, flags=flags), self.assertRaisesRegex(ValueError, reason):
                        self.run_offline("--team", str(path), *flags)

    @unittest.skipIf(sys.version_info < (3, 11), "TOML needs Python 3.11")
    def test_ACT_01_preview_and_missing_tool(self):
        git(self.root, "remote", "add", "origin", "https://github.com/owner/project.git")
        path = self.root / "team.toml"
        path.write_text('[coder]\nagent="pi"')
        preview = json.loads(self.run_offline("--team", str(path))[0])
        self.assertEqual(preview["team"]["Coder"], {"agent": "pi"})
        with patch.object(Path, "cwd", return_value=self.root), patch("workspace.check_plan", return_value={"progress": {}, "tasks": []}), \
                patch("run.shutil.which", side_effect=lambda t: None if t == "pi" else t), \
                patch("run.GitHub", side_effect=AssertionError("Unexpected publication")), \
                patch("builtins.print"), self.assertRaisesRegex(ValueError, "Missing pi"):
            run.main(["example", "--team", str(path), "--publish"])

    def test_REX_02_unavailable(self):
        for state in ("blocked", "all_done"):
            info = dict(state=state, changeDir=str(self.root / self.plan))
            with patch("workspace.command", return_value=json.dumps(info)):
                with self.assertRaises(ValueError):
                    check_plan(self.root, "example")

    def test_REX_02_preview_partial_plan(self):
        git(self.root, "remote", "add", "origin", "git@github.com:owner/project.git")
        (self.root / "code").write_text("uncommitted feature")
        output = self.run_offline(complete=1)
        self.assertEqual(origin(self.root)[1], "owner/project")
        preview = json.loads(output[0])
        self.assertEqual(preview["excluded_edit_count"], 1)
        self.assertIn("excluded edits", output[1])
