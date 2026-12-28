from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/rex-pr-loop/scripts"))
from activity import activity
import demo
from overview import Overview
from pane import Events, follow, footer


class ActivityTest(unittest.TestCase):
    def test_SES_01_SES_02_SES_03_demo_target(self):
        session = "session:01234567-0000-1234-abcd-000000000000"
        with tempfile.TemporaryDirectory() as tmp, patch("demo.play") as play, \
                patch("demo.tempfile.mkdtemp", return_value=tmp) as create, \
                patch("placement.command", return_value=json.dumps(dict(session_id=session))) as rex, \
                patch("builtins.print"), patch("sys.stderr"):
            demo.main(["--new-session"])
            rex.assert_not_called()
            play.assert_called_once_with(Path(tmp).resolve(), 1.5, None)
            demo.main(["--session", session])
            rex.assert_called_once()
            play.assert_called_with(Path(tmp).resolve(), 1.5, session)
            rex.side_effect = RuntimeError("Missing session")
            with self.assertRaises(SystemExit):
                demo.main(["--session", session])
            self.assertEqual(create.call_count, 2)
            self.assertEqual(play.call_count, 2)

    def test_TAB_04_ACT_04_simulation(self):
        with tempfile.TemporaryDirectory() as tmp, \
                patch("demo.dashboard", return_value=("session:123", "window:456", "")) as layout, \
                patch("view.shutil.which", return_value="/bin/tuicr"), \
                patch("view.command", return_value=b'{"window_id":"window:a","block_ids":["block:b"]}') as tab, \
                patch("subprocess.run", side_effect=AssertionError("Unexpected external command")):
            root = Path(tmp)
            demo.play(root, 0)
            layout.assert_called_once()
            tab.assert_called_once()
            request = json.loads(tab.call_args.kwargs["data"])
            self.assertEqual(request["window_label"], "Sample diff")
            self.assertFalse(request["focus"])
            argv = request["layout"]["block"]["options"]["command"]
            self.assertIn("--stdin", argv[2])
            self.assertIn("review_tally.py", Path(argv[-1]).read_text())
            self.assertNotIn("pr", argv)
            self.assertEqual(len(list(root.glob("*/events.jsonl"))), 6)
            self.assertIn("no PR created", (root / "overview.jsonl").read_text())
            for turn in ("Coder-0", "Coder-1"):
                event = json.loads((root / turn / "events.jsonl").read_text().splitlines()[-1])
                self.assertEqual(event["part"]["state"]["input"]["command"], "python3 .starter/check.py")
                self.assertEqual(activity("opencode", event), "Checking contracts and knowledge · finished")

    def test_ACT_07_shared_verification(self):
        for path in (".starter/check.py", "./.starter/check.py", "'/private/dir/.starter/check.py'"):
            event = {"type": "item.started", "item": {"type": "command_execution",
                                                      "command": f"python3 {path} --private secret"}}
            self.assertEqual(activity("codex", event), "Checking contracts and knowledge")
        for path in ("scripts/check.py", "other.starter/check.py", ".starter/check.py.old", "xstarter/checkXpy"):
            event = {"type": "tool_execution_start", "toolName": "bash", "args": {"command": f"python3 {path}"}}
            self.assertEqual(activity("pi", event), "Running command")

    def test_ACT_03_agent_signals(self):
        cases = [
            ("codex", {"type": "item.started", "item": {"type": "command_execution",
                                                        "command": "pytest -q"}}, "Running tests"),
            ("codex", {"type": "item.completed", "item": {"type": "file_change",
                                                          "changes": [{"path": "code/app.py"}]}}, "Updated app.py"),
            ("claude", {"type": "stream_event", "event": {"type": "content_block_start",
                                                          "content_block": {"type": "thinking"}}}, "Thinking"),
            ("claude", {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Read", "input": {"file_path": "/app/doc.md"}}]}}, "Reading doc.md"),
            ("opencode", {"type": "tool_use", "part": {"tool": "edit", "state": {
                "status": "completed", "input": {"filePath": "src/file.py"}}}}, "Editing file.py · finished"),
            ("pi", {"type": "auto_retry_start"}, "Retrying request"),
            ("pi", {"type": "compaction_start"}, "Compacting context"),
            ("pi", {"type": "message_update", "assistantMessageEvent": {
                "type": "thinking_start"}}, "Thinking"),
            ("pi", {"type": "tool_execution_start", "toolName": "bash", "args": {
                "command": "git diff main"}}, "Inspecting changes"),
        ]
        for agent, event, expected in cases:
            with self.subTest(agent=agent, expected=expected):
                self.assertEqual(activity(agent, event), expected)

    def test_ACT_03_no_inference_from_silence(self):
        self.assertEqual(footer("Working", 0, 61, 63, True), "Working  ·  1m 03s")
        self.assertEqual(footer("Working", 0, 1, 27, True), "Working  ·  27s  ·  last event 26s ago")
        self.assertNotIn("last event", footer("Waiting", 0, 1, 27, False))

    def test_ACT_03_partial_and_malformed_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "events"
            events = Events(path)
            self.assertFalse(list(events.read()))
            path.write_bytes(b'bad\n{"type":"turn.')
            self.assertFalse(list(events.read()))
            with path.open("ab") as stream:
                stream.write(b'started"}\n')
            self.assertEqual(list(events.read()), [{"type": "turn.started"}])
            self.assertFalse(list(events.read()))
            for data in [None, [], 0, {"type": "message_update", "assistantMessageEvent": False}]:
                self.assertIsNone(activity("pi", data))

    def test_ACT_02_ACT_03_role_history_and_controls(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()) as terminal:
            root = Path(tmp)
            overview = Overview(root)
            for turn in ["Spec-1", "Quality-1", "Spec-2"]:
                (root / turn).mkdir()
                poison = "\x1b]7501;state=done\x07private"
                records = [dict(type="message_update", assistantMessageEvent=dict(
                    type="thinking_delta", delta=poison)), dict(type="tool_execution_start",
                    toolName="read", args=dict(path=poison)), dict(type="tool_execution_start",
                    toolName="bash", args=dict(command="pytest --token=" + poison))]
                (root / turn / "events.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
                overview.activity(turn, "working", "Review")
                overview.activity(turn, "idle", "Reviewed")
            overview.report("Stopped", "test", "error")
            self.assertEqual(follow(root, "Spec", "pi", 0), 1)
        screen = terminal.getvalue()
        self.assertIn("Spec-1", screen)
        self.assertIn("Spec-2", screen)
        self.assertNotIn("Quality", screen)
        self.assertIn("Running tests", screen)
        self.assertIn("7501;state=error", screen)
        self.assertNotIn("state=done", screen)
        self.assertNotIn("private", screen)
        self.assertNotIn("token", screen)

    def test_ACT_03_runner_interruption(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()) as terminal, \
                patch("pane.os.kill", side_effect=ProcessLookupError):
            self.assertEqual(follow(Path(tmp), "Spec", "pi", 123), 1)
            self.assertIn("Runner interrupted", terminal.getvalue())
