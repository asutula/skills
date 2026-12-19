import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/rex-pr-loop/scripts"))
from agents import AGENTS, final_result, launch_args, team, validate_choice
from workers import result, schema


def response(agent, folder, message):
    text = json.dumps(message)
    if agent == "codex":
        (folder / "result.json").write_text(text)
        events = [dict(type="turn.completed")]
    if agent == "claude":
        events = [dict(type="result", subtype="success", is_error=False, structured_output=message)]
    if agent == "opencode":
        events = [dict(type="step_start"), dict(type="text", part=dict(text=text)),
                  dict(type="step_finish", part=dict(reason="stop"))]
    if agent == "pi":
        events = [dict(type="message_end", message=dict(role="assistant", stopReason="stop",
                                                       content=[dict(type="text", text=text)])),
                  dict(type="agent_settled", aborted=False)]
    (folder / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))


class AgentTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ok = dict(decision="approve", body="Verified", findings=[], replies=[])

    def test_ACT_01_team(self):
        self.assertEqual([v["agent"] for v in team().values()], ["codex"] * 3)
        if sys.version_info < (3, 11):
            self.skipTest("TOML needs Python 3.11")
        path = self.root / "team.toml"
        path.write_text('[coder]\nagent="opencode"\nmodel="provider/name"\n[reviewers.quality]\nagent="pi"')
        self.assertEqual(team(path), {"Coder": dict(agent="opencode", model="provider/name"),
                                      "Spec": dict(agent="codex"), "Quality": dict(agent="pi")})
        for config in ['[reviewer]', '[reviewers.qualty]', '[coder]\nagent="shell"',
                       '[coder]\nagent="pi"\nmodel="--auto"', '[coder]\nagent="pi"\nargs="abc"']:
            path.write_text(config)
            with self.assertRaises(ValueError):
                team(path)

    def test_ACT_01_review_tools(self):
        (self.root / "schema.json").write_text(json.dumps(schema("Quality")))
        for agent in AGENTS:
            env = {}
            args = launch_args(self.root, agent, "read-only", dict(agent=agent, model="x"), env)
            self.assertIn("x", args)
            self.assertNotIn("--auto", args)
            if agent == "codex":
                self.assertIn("read-only", args)
                self.assertIn("--json", args)
            elif agent == "opencode":
                self.assertIn("--standalone", args)
                cfg = json.loads(env["OPENCODE_CONFIG_CONTENT"])
                perms = cfg["agents"][args[args.index("--agent") + 1]]["permissions"]
                self.assertEqual(perms[0], dict(action="*", resource="*", effect="deny"))
                self.assertEqual([r["action"] for r in perms[1:]], ["read", "glob", "grep"])
            else:
                self.assertIn("--no-mcp" if agent == "pi" else "--strict-mcp-config", args)
                tools = args[args.index("--tools") + 1].lower().split(",")
                self.assertIn("read", tools)
                self.assertFalse(set(tools) & {"bash", "edit", "write"})

    def test_TEAM_02_TEAM_05_native_arguments(self):
        (self.root / "schema.json").write_text("{}")
        cases = [
            ("codex", "example", "high", ["--model", "example", "-c", 'model_reasoning_effort="high"']),
            ("codex", None, "custom-mode", ["-c", 'model_reasoning_effort="custom-mode"']),
            ("claude", "sonnet", "xhigh", ["--model", "sonnet", "--effort", "xhigh"]),
            ("claude", None, "max", ["--effort", "max"]),
            ("pi", "vendor/id:v2", "off", ["--model", "vendor/id:v2", "--thinking", "off"]),
            ("pi", None, "minimal", ["--thinking", "minimal"]),
            ("opencode", "provider/org/id", "deep-v2", ["--model", "provider/org/id#deep-v2"]),
            ("pi", "vendor/id:high", None, ["--model", "vendor/id:high"]),
            ("opencode", "provider/id#low", None, ["--model", "provider/id#low"]),
        ]
        for mode in ("workspace-write", "read-only"):
            for agent, model, level, expected in cases:
                with self.subTest(mode=mode, agent=agent, model=model, level=level):
                    defaults = {}
                    base = launch_args(self.root, agent, mode, {"agent": agent}, defaults)
                    for flag in ("--model", "-c", "--effort", "--thinking"):
                        self.assertNotIn(flag, base)
                    choice = dict(agent=agent)
                    if model:
                        choice["model"] = model
                    if level:
                        choice["reasoning"] = level
                    validate_choice("Example", choice)
                    env = {}
                    args = launch_args(self.root, agent, mode, choice.copy(), env)
                    # All unrelated launch flags and permission settings must stay identical.
                    end = {"codex": "--output-schema", "opencode": "--agent"}.get(agent)
                    pos = base.index(end) if end in base else len(base)
                    self.assertEqual(args, base[:pos] + expected + base[pos:])
                    self.assertEqual(env, defaults)

    @unittest.skipIf(sys.version_info < (3, 11), "TOML needs Python 3.11")
    def test_TEAM_05_codex_config_is_a_string(self):
        import tomllib
        for level in ("true", "123", "custom-mode", 'a"b\\c'):
            choice = dict(agent="codex", reasoning=level)
            validate_choice("Coder", choice)
            args = launch_args(self.root, "codex", "workspace-write", choice, {})
            self.assertEqual(tomllib.loads(args[args.index("-c") + 1]), {"model_reasoning_effort": level})

    def test_ACT_05_final_records(self):
        for agent in AGENTS:
            folder = self.root / agent
            folder.mkdir()
            response(agent, folder, self.ok)
            self.assertEqual(result("Spec", final_result(folder, agent)), self.ok)

    def test_ACT_05_reject_failure_after_apparent_success(self):
        for agent, failure in [
            ("pi", {"type": "agent_settled", "aborted": True}),
            ("pi", {"type": "agent_end"}),
            ("opencode", {"type": "step_finish", "part": {"reason": "length"}}),
            ("claude", {"type": "result", "is_error": True, "subtype": "error_during_execution"}),
            ("codex", {"type": "turn.failed"}),
        ]:
            response(agent, self.root, self.ok)
            with (self.root / "events.jsonl").open("a") as stream:
                stream.write(json.dumps(failure) + "\n")
            with self.assertRaises(ValueError):
                final_result(self.root, agent)

    def test_ACT_05_ignore_progress_and_tool_text(self):
        for agent in AGENTS:
            (self.root / "events.jsonl").write_text(json.dumps(
                dict(type="tool_execution_end", result=self.ok)))
            with self.assertRaises(ValueError):
                final_result(self.root, agent)
