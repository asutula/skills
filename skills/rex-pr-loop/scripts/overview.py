"""One-way progress feed for the Overview tab. Only the runner writes it."""

import base64
from datetime import datetime
import json
import os
from pathlib import Path
import sys
import time


class Overview:
    def __init__(self, directory):
        self.path = directory / "overview.jsonl"

    def activity(self, turn, state, text):
        role = turn.split("-")[0]
        record = [role, turn, state, text]
        with self.path.with_name("activity.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record) + "\n")

    def report(self, title, detail, state="working"):
        # One short record per milestone. Never pass terminal control sequences through.
        text = " ".join(str(detail).split())
        text = "".join(char for char in text if char.isprintable())
        record = [datetime.now().strftime("%H:%M:%S"), state, title, text[:500]]
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record) + "\n")
        if state in ("done", "error"):
            self.activity("*", state, "Run complete" if state == "done" else "Run stopped · see Overview")

    def __enter__(self):
        return self

    def __exit__(self, kind, error, traceback):
        if error is not None:
            self.report("Stopped", str(error) or kind.__name__, "error")


def status(state, text):
    message = base64.b64encode(text.encode()).decode()
    return f"\033]7501;state={state}:app=rex-pr-loop:msg={message}\033\\"


def display(timestamp, state, title, detail):
    report = status(state, f"{title} · {detail}")
    color = {"working": 36, "done": 32, "error": 31}[state]
    print(f"{report}\033[2m{timestamp}\033[0m  \033[1;{color}m{title:<15}\033[0m  {detail}",
          flush=True)


def follow(path, runner_pid):
    print("\n  \033[1mREX   /   PR REVIEW\033[0m\n", flush=True)
    with path.open(encoding="utf-8") as stream:
        pending = ""
        while True:
            pending += stream.readline()
            if pending.endswith("\n"):
                record = json.loads(pending)
                pending = ""
                display(*record)
                if record[1] in ("done", "error"):
                    return 0 if record[1] == "done" else 1
                continue
            try:
                os.kill(runner_pid, 0)
            except ProcessLookupError:
                # The final write can race the liveness check.
                if path.stat().st_size > stream.tell():
                    continue
                display(time.strftime("%H:%M:%S"), "error", "Interrupted",
                        "Runner exited without a final result. Inspect the run before retrying.")
                return 1
            time.sleep(0.25)


if __name__ == "__main__":
    sys.exit(follow(Path(sys.argv[1]), int(sys.argv[2])))
