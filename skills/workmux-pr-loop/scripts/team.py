"""Keep the coder and independent reviewers in one dedicated Rex session."""

import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import time


REVIEWERS = {
    "behavior": "Trace the requested behavior end to end. Look for omissions and surprising user outcomes.",
    "failure": "Try to break the implementation. Check boundaries, regressions, error paths and test gaps.",
    "engineering": """Check implementation correctness and code quality against this project's decisions.
Start with the changed paths and applicable AGENTS.md files. Read relevant architecture
and decision records, coding guidelines and tooling configuration. Where OKF is used,
search project knowledge by affected path and topic, then read the relevant concepts.
Verify sources belong to this worktree and check their status and scope. Compare nearby
implementations, existing APIs, libraries and tests. Check invariants, module boundaries,
dependency choices, reuse, duplication, readability, complexity and maintainability.

On every verdict, including approval, provide private evidence mapping each source
(repository path or OKF ID) to what you checked and how it applies. If guidance is sparse,
say so and use concrete code or config references. Never invent a rule. Report blocked
if required guidance is inaccessible or materially contradictory.

For every new comment or keep_open decision, include basis "violation" for an applicable
documented rule or "defect" for a demonstrable engineering problem. Omit basis on resolve.
In the public body, cite the rule when safe or demonstrate the failure. Explain impact
and propose a remedy.
Subjective preferences belong only in the review summary as optional suggestions.
Never request changes or keep a thread open for preference alone. Keep private notes out
of public text. Summarize the engineering checks in the public review body.""",
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def run(*args, cwd=None, data=None, env=None, timeout=120):
    result = subprocess.run(args, cwd=cwd, env=env, input=data or "", text=True,
                            capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"{args[:2]} failed ({result.returncode}). "
                           f"{result.stderr.strip() or result.stdout.strip()}")
    return result.stdout.strip()


def note(directory, message):
    line = time.strftime("%H:%M:%S  ") + message
    print(line, flush=True)
    with (directory / "progress").open("a") as log:
        print(line, file=log)


def dashboard(directory, name):
    # A fresh session gives workmux a known backend anchor even from a background caller.
    note(directory, f"{name}   •   workmux PR loop")
    server = json.loads(run("rex", "server", "status", "--json"))["endpoint"]
    require(server.startswith("unix:"), "Use a local Rex Unix socket")
    rex = ["rex", "-S", server]
    # Workmux previews the bottom rows, including the gap above Codex's footer.
    # Leave room for the coder and all three reviewer rows on short terminals.
    receipt = json.loads(run(*rex, "new", name, "--window", "Team", "--json",
                             "-c", os.getcwd(), "--shell=none", "--env", "PATH",
                             "--", shutil.which("workmux"), "dashboard", "--session",
                             "--preview-size", "68"))
    session = receipt["session_id"]
    anchor = receipt["initial_windows"][0]["block_ids"][0]
    print(f"Rex session {session}", flush=True)
    note(directory, "Agents preview   Ctrl+U scroll up   Ctrl+D scroll down")
    run(*rex, "split", "-s", session, "-b", anchor, "--split=below", "--ratio", "12",
        "--label", "PR progress", "--focus=false", "--shell=none", "--", "tail", "-n", "50",
        "-f", str(directory / "progress"))
    command = shlex.quote(shutil.which("codex")) + " --sandbox workspace-write"
    (directory / "layout.yaml").write_text(
        f"agent: {json.dumps(command)}\npanes:\n  - command: <agent>\n")
    return dict(server=server, session=session, anchor=anchor, members={})


def rename_orchestrator(directory, team, pane, change):
    """A full Rex block ID also selects the session containing that pane."""
    rex = ["rex", "-S", team["server"]]
    try:
        require(pane.startswith("block:"), "Expected a full Rex pane ID")
        view = json.loads(run(*rex, "window", "ls", "-s", pane, "--json"))
        session = view["session_id"]
        windows = [w["window_id"] for w in view["windows"] for layer in w["layers"]
                   for block in layer["blocks"] if block["block_id"] == pane]
        require(session != team["session"] and len(windows) == 1,
                "Could not verify the caller outside the Team session")
        run(*rex, "window", "rename", "-s", session, windows[0], change)
    except (OSError, subprocess.TimeoutExpired, RuntimeError, ValueError, KeyError, TypeError) as error:
        # The coder is already running. A label failure must never prompt a second launch.
        note(directory, f"Could not rename the orchestrator tab. {error}")


def mux(team, *args):
    env = dict(os.environ, REX_SERVER=team["server"], REX_BLOCK=team["anchor"])
    for key in ("TMUX", "TMUX_PANE", "ZELLIJ", "KITTY_WINDOW_ID", "WEZTERM_PANE"):
        env.pop(key, None)
    return run("workmux", *args, env=env)


def blocks(team):
    snapshot = json.loads(run("rex", "-S", team["server"], "window", "ls",
                              "-s", team["session"], "--json"))
    ids = {block["block_id"] for window in snapshot["windows"]
           for layer in window["layers"] for block in layer["blocks"]}
    require(snapshot["session_id"] == team["session"] and team["anchor"] in ids,
            "Rex Team tab is missing")
    return ids


def activity(team):
    ids = blocks(team)
    report = json.loads(mux(team, "status", "--json"))
    require(report["context"]["backend"] == "rex", "workmux did not select Rex")
    states = {}
    for role, member in team["members"].items():
        agents = [a for a in report["agents"] if a["pane_id"] in ids
                  and a["pane_id"] == member["pane"] and a["branch"] == member["branch"]
                  and Path(a["workdir"]).resolve() == Path(member["path"])]
        states[role] = agents[0]["status"] if len(agents) == 1 else "untracked"
    return states


def dispatch(directory, state, role, brief):
    team = state["team"]
    stage = state["stage"]
    filename = directory / f"{stage}-{role}.md"
    filename.write_text(brief)
    prompt = f"Read the assignment at {filename} and complete it now. Report any blocker."
    member = team["members"].get(role)
    if member is None:
        branch = role + "-" + directory.name
        before = blocks(team)
        options = ["--mode", "window", "--background", "--config",
                   str(directory / "layout.yaml"), "--prompt", prompt]
        if role == "coder" and "proposal" in state:
            require(Path(mux(team, "path", branch)).resolve() == Path(state["coder_path"]),
                    "Workmux lost the prepared proposal worktree")
            mux(team, "open", branch, *options)
        else:
            mux(team, "add", branch, "--name", branch, "--base", state["head"],
                "--local", "--no-hooks", "--no-file-ops", *options)
        new = blocks(team) - before
        require(len(new) == 1, f"Inspect Rex tabs for {branch}. Expected one new pane")
        path = Path(mux(team, "path", branch)).resolve()
        member = dict(branch=branch, path=str(path), pane=new.pop())
        team["members"][role] = member
        require(run("git", "branch", "--show-current", cwd=path) == branch,
                f"Wrong worktree for {role}")
    else:
        require(activity(team)[role] == "done", f"{role} is not idle. Inspect Rex")
        if role in REVIEWERS:
            path = member["path"]
            require(not run("git", "status", "--porcelain", cwd=path)
                    and run("git", "branch", "--show-current", cwd=path) == member["branch"],
                    f"Inspect modified reviewer worktree {path}")
            run("git", "merge", "--ff-only", state["head"], cwd=path)
            require(run("git", "rev-parse", "HEAD", cwd=path) == state["head"],
                    "Reviewer checkout differs from PR")
        mux(team, "send", member["pane"], "--wait", "--until", "working,done,waiting",
            "--timeout", "30", prompt)
    note(directory, f"{stage}   {role}   →   {state['head'][:10]}")
