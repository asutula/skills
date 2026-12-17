"""Open a run's PR in a temporary tuicr layer above its Rex Overview."""

import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys

from workspace import command


def offer(directory, session, window, url, report):
    if not window:
        report("Review", f"tuicr pr {url}")
        return
    path = directory / "view.json"
    path.write_text(json.dumps(dict(session=session, window=window, url=url)))
    launch = shlex.join(["python3", str(Path(__file__).resolve()), str(directory)])
    report("Review in Rex", launch)
    print(f"Review in Rex  {launch}", flush=True)


def show(directory):
    info = json.loads((directory / "view.json").read_text())
    session, window, url = info["session"], info["window"], info["url"]
    if (not re.fullmatch(r"session:[a-f0-9-]+", session)
            or not re.fullmatch(r"window:[a-f0-9-]+", window)
            or not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+/pull/[1-9][0-9]*", url)):
        raise ValueError("Invalid Rex target or PR URL")
    viewer = shutil.which("tuicr")
    if not viewer:
        raise ValueError(f"Install tuicr for the Rex view or open {url}")
    root = directory.resolve() / "worktree"
    options = dict(command=[viewer, "--no-update-check", "pr", url],
                   cwd=str(root), env={"PATH": os.environ["PATH"]}, shell="none", login=False)
    block = dict(flavor="com.superlogical.terminal.shell", label="Review", options=options)
    layer = dict(window_id=window, bounds=[0.025, 0.025, 0.95, 0.95],
                 layout=dict(block=block), focus=True)
    created = command(root, "rex", "api", "call", "-s", session, "session.new_layer", "-",
                      data=json.dumps(layer).encode())
    return json.loads(created)["block_ids"][0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Run directory containing view.json")
    try:
        print(show(parser.parse_args().directory))
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, IndexError,
            subprocess.TimeoutExpired) as error:
        sys.exit(f"Could not open review. {error}")
