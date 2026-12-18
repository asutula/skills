"""Open the run's pull request in a background tuicr tab in Rex."""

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


VIEW_ERRORS = (OSError, ValueError, KeyError, TypeError, RuntimeError, IndexError,
               subprocess.TimeoutExpired)


def offer(directory, session, window, url, report, suffix=""):
    """The viewer never gates the reviews. Run once after opening the draft."""
    if not window:
        report("Review", f"tuicr pr {url}")
        return
    launch = shlex.join(["python3", str(Path(__file__).resolve()), str(directory)])
    try:
        info = dict(session=session, window=window, url=url, suffix=suffix)
        (directory / "view.json").write_text(json.dumps(info))
        show(directory)
    except VIEW_ERRORS as error:
        report("Review tab", f"Unavailable · {error}")
    else:
        report("Review tab", f"PR #{url.rsplit('/', 1)[1]}{suffix} · use :reload after updates")
    report("Reopen review", launch)
    print(f"Reopen review  {launch}", flush=True)


def new_tab(root, session, window, title, build_command, previous=""):
    viewer = shutil.which("tuicr")
    if not viewer:
        raise ValueError("Install tuicr to view the review in Rex")
    options = dict(command=build_command(viewer), cwd=str(root), env={"PATH": os.environ["PATH"]},
                   shell="none", login=False)
    block = dict(flavor="com.superlogical.terminal.shell", label="tuicr", options=options)
    # Each Overview owns one viewer. Only a deliberately closed tab needs a new key.
    request = dict(window_label=title, layout=dict(block=block), focus=False,
                   idempotency_key=f"{window}-tuicr-{previous}")
    created = json.loads(command(root, "rex", "api", "call", "-s", session,
                                 "session.new_window", "-", data=json.dumps(request).encode(),
                                 timeout=12))
    block_id = created["block_ids"][0]
    if not created["window_id"] or not isinstance(block_id, str) or not block_id:
        raise ValueError("Missing Rex review tab identifiers")
    return block_id


def show(directory):
    path = directory / "view.json"
    info = json.loads(path.read_text())
    session, window, url = info["session"], info["window"], info["url"]
    if (not re.fullmatch(r"session:[a-f0-9-]+", session)
            or not re.fullmatch(r"window:[a-f0-9-]+", window)
            or not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+/pull/[1-9][0-9]*", url)):
        raise ValueError("Invalid Rex target or PR URL")
    root = directory.resolve() / "worktree"
    previous = info.get("block", "")
    if previous:
        blocks = json.loads(command(root, "rex", "block", "ls", "-s", session, "--json"))
        if any(b["block_id"] == previous for b in blocks["blocks"]):
            return previous
    title = f"PR #{url.rsplit('/', 1)[1]}" + info.get("suffix", "")
    info["block"] = new_tab(root, session, window, title,
                            lambda viewer: [viewer, "--no-update-check", "pr", url], previous)
    path.write_text(json.dumps(info))
    return info["block"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Run directory containing view.json")
    try:
        print(show(parser.parse_args().directory))
    except VIEW_ERRORS as error:
        sys.exit(f"Could not open review. {error}")
