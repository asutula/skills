"""Play a simulated review in Rex. No agent or GitHub calls."""

import argparse
import json
from pathlib import Path
import tempfile
import time

from overview import Overview
from placement import check_session, session_options
from view import VIEW_ERRORS, new_tab
from workers import dashboard


TEAM = {"Coder": {"agent": "opencode"}, "Spec": {"agent": "codex"}, "Quality": {"agent": "claude"}}

SAMPLE = """diff --git a/review_tally.py b/review_tally.py
new file mode 100644
--- /dev/null
+++ b/review_tally.py
@@ -0,0 +1,6 @@
+import json
+import sys
+from collections import Counter
+
+counts = Counter(item["status"] for item in json.load(sys.stdin)["findings"].values())
+print(f"{counts['open']} open, {counts['resolved']} resolved")
diff --git a/README.md b/README.md
--- a/README.md
+++ b/README.md
@@ -1 +1,4 @@
 # Review tally
+
+With no findings the input is `{"findings": {}}`.
+Expected output is `0 open, 0 resolved`.
"""


def sample_tab(root, session, window, suffix, overview):
    diff = root.parent / "sample.diff"
    try:
        diff.write_text(SAMPLE)
        # --stdin consumes the patch and tuicr reads interactive keys from its TTY.
        new_tab(root, session, window, "Sample diff" + suffix, lambda viewer: [
            "/bin/sh", "-c", 'exec "$1" --no-update-check --stdin < "$2"', "sample", viewer, str(diff)])
    except VIEW_ERRORS as error:
        overview.report("Sample diff", f"Unavailable · {error}")
    else:
        overview.report("Sample diff", "tuicr · local example of the final revision")


def play(directory, interval, session=None):
    root = directory / "worktree"
    root.mkdir()
    with Overview(directory) as overview:
        overview.report("Demo", "Simulated events · no GitHub writes")
        session, window, suffix = dashboard(root, overview, TEAM, session)

        def start(turn, revision):
            (directory / turn).mkdir()
            overview.activity(turn, "working", revision)

        def emit(turn, **event):
            with (directory / turn / "events.jsonl").open("a") as stream:
                stream.write(json.dumps(event) + "\n")

        def coder(turn, path):
            start(turn, "Review tally")
            emit(turn, type="step_start")
            time.sleep(interval)
            for tool, args in [("read", {"filePath": "tasks.md"}), ("edit", {"filePath": path}),
                               ("shell", {"command": "python3 .starter/check.py"})]:
                emit(turn, type="tool_use", part={"tool": tool, "state": {"status": "completed", "input": args}})
                time.sleep(interval)
            overview.activity(turn, "idle", "Contracts and knowledge checked · awaiting review")

        coder("Coder-0", "review_tally.py")
        sample_tab(root, session, window, suffix, overview)
        for number in (1, 2):
            revision = f"Revision {number}"
            spec, quality = f"Spec-{number}", f"Quality-{number}"
            overview.report(revision, "Reviewers running")
            start(spec, revision)
            start(quality, revision)
            emit(quality, type="stream_event", event={"type": "content_block_start",
                                                       "content_block": {"type": "thinking"}})
            for command in ("git diff", "openspec validate", "python3 -m unittest"):
                emit(spec, type="item.started", item={"type": "command_execution", "command": command})
                time.sleep(interval)
                if command == "git diff":
                    emit(quality, type="assistant", message={"content": [
                        {"type": "tool_use", "name": "Read", "input": {"file_path": "review_tally.py"}}]})
            emit(quality, type="user", message={"content": [{"type": "tool_result"}]})
            overview.activity(quality, "idle", "Approved")
            if number == 1:
                overview.activity(spec, "idle", "Requested an empty example")
                overview.report("Spec", "One open finding · missing example")
                coder("Coder-1", "README.md")
                overview.report("Coder", "Added example and replied")
            else:
                overview.activity(spec, "idle", "Verified example · approved")
        overview.report("Findings", "0 open · 1 resolved")
        overview.report("Demo complete", "Simulated approvals · no PR created", "done")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interval", type=float, default=1.5, help="seconds per sample step")
    session_options(parser)
    args = parser.parse_args(argv)
    if not 0 <= args.interval <= 60:
        parser.error("Choose an interval from 0 to 60 seconds")
    try:
        check_session(Path.cwd(), args.session)
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))
    directory = Path(tempfile.mkdtemp(prefix="rex-review-demo-")).resolve()
    print(f"Simulated run {directory}", flush=True)
    play(directory, args.interval, args.session)


if __name__ == "__main__":
    main()
