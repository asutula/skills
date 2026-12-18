"""Follow a role across turns. Only the runner writes the role timeline."""

from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import sys
import time

from activity import activity
from overview import status


COLORS = {"Coder": 81, "Spec": 141, "Quality": 215}
RESET = "\033[0m"
CLEAR = "\r\033[2K"


def duration(seconds):
    minutes, seconds = divmod(int(seconds), 60)
    return f"{minutes}m {seconds:02}s" if minutes else f"{seconds}s"


def footer(label, started, last, now, active):
    parts = [label, duration(now - started)]
    if active and now - last >= 10:
        parts.append(f"last event {duration(now - last)} ago")
    return "  ·  ".join(parts)


class Events:
    """Tail a JSONL file, including records split across writes."""
    def __init__(self, path):
        self.path = path
        self.offset = 0

    def read(self):
        if not self.path.is_file():
            return
        with self.path.open("rb") as stream:
            stream.seek(self.offset)
            for line in stream:
                if not line.endswith(b"\n"):
                    break
                self.offset += len(line)
                try:
                    record = json.loads(line)
                except (ValueError, RecursionError):
                    continue
                yield record


class Pane:
    def __init__(self, directory, role, agent):
        self.directory = directory
        self.role = role
        self.agent = agent
        self.color = f"\033[38;5;{COLORS[role]}m"
        self.events = None
        self.started = self.last = time.monotonic()
        self.label, self.state = "", "idle"
        self.previous_footer = ""
        print(f"\n {self.color}\033[1m{role.upper()}{RESET}   /   {agent}\n", flush=True)
        wait = "Waiting for the plan" if role == "Coder" else "Waiting for implementation"
        self.show(wait, "idle")

    def show(self, label, state="working"):
        if label == self.label and state == self.state:
            return
        self.label, self.state = label, state
        self.previous_footer = ""
        now = datetime.now().strftime("%H:%M:%S")
        color = {"done": "\033[32m", "error": "\033[31m", "blocked": "\033[33m"}.get(state, self.color)
        print(CLEAR + status(state, f"{self.role} · {label}") +
              f" \033[2m{now}{RESET}  {color}│{RESET} {label}", flush=True)

    def observe(self):
        if self.events:
            for event in self.events.read():
                self.last = time.monotonic()
                label = activity(self.agent, event)
                if label:
                    self.show(label)

    def transition(self, turn, state, text):
        self.observe()
        self.events = None
        self.started = self.last = time.monotonic()
        if state == "working":
            self.events = Events(self.directory / turn / "events.jsonl")
            print(f"{CLEAR}\n {self.color}━━ {turn}  ·  {text}{RESET}", flush=True)
            self.show("Starting")
        else:
            self.show(text, state)

    def tick(self):
        self.observe()
        line = footer(self.label, self.started, self.last, time.monotonic(), bool(self.events))
        width = max(1, shutil.get_terminal_size().columns - 5)
        if len(line) > width:
            # Keep the clocks visible in a narrow split.
            clocks = line[len(self.label):]
            line = self.label[:max(0, width - len(clocks) - 1)] + "…" + clocks
        if line != self.previous_footer:
            self.previous_footer = line
            print(f"{CLEAR} {self.color}● {line[-width:]}{RESET}", end="", flush=True)


def follow(directory, role, agent, pid):
    pane = Pane(directory, role, agent)
    feed = Events(directory / "activity.jsonl")
    exited = False
    while True:
        for target, turn, state, text in feed.read():
            if target in (role, "*"):
                pane.transition(turn, state, text)
                if target == "*":
                    return int(state == "error")
        if exited:
            pane.show("Runner interrupted", "error")
            return 1
        pane.tick()
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            # Drain any final write that raced the last read.
            exited = True
            continue
        time.sleep(0.25)


if __name__ == "__main__":
    sys.exit(follow(Path(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4])))
