"""Preview an OpenSpec handoff or publish it for two-agent review in Rex."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from agents import team
from placement import check_session, session_options
from workspace import changed, check_plan, git, prepare
from review import GitHub, origin, run_loop


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("change")
    parser.add_argument("--team", type=Path, help="TOML file selecting agents and models per role")
    parser.add_argument("--publish", action="store_true", help="run agents, push and post on GitHub")
    parser.add_argument("--base", help="override origin's default branch")
    parser.add_argument("--rounds", type=int, default=4, help="maximum review rounds (default 4)")
    session_options(parser)
    args = parser.parse_args(argv)
    if args.rounds < 1:
        parser.error("--rounds must be positive")
    choices = team(args.team)
    root = Path.cwd().resolve()
    if Path(git(root, "rev-parse", "--show-toplevel")).resolve() != root:
        parser.error("Run from the target repository root")
    progress = check_plan(root, args.change)
    start = git(root, "rev-parse", "HEAD")
    local = changed(root)
    files = {p for p in local if p.startswith(f"openspec/changes/{args.change}/")}
    try:
        _, repo = origin(root)
    except (RuntimeError, ValueError) as error:
        if args.publish:
            raise
        print(f"Publication unavailable. {error}")
        repo = None
    print(json.dumps(dict(change=args.change, root=str(root), head=start,
                          github=repo, progress=progress, excluded_edit_count=len(local - files),
                          base=args.base or "origin default", local_plan_edits=sorted(files),
                          rounds=args.rounds, team=choices, rex_session=args.session or "new"),
                     indent=2), flush=True)
    if progress.get("complete") and local - files:
        print("Warning: completed tasks may depend on excluded edits. Verify them against HEAD.",
              flush=True)
    if not args.publish:
        print("Preview only. No workers started or GitHub writes made.")
        return

    for tool in ("rex", "gh", *sorted({choice["agent"] for choice in choices.values()})):
        if not shutil.which(tool):
            raise ValueError(f"Missing {tool}")
    check_session(root, args.session)
    github = GitHub(root, args.base)
    parent = Path.home() / ".local/state/rex-pr-loop"
    parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix=args.change + "-", dir=parent))
    target = directory / "worktree"
    branch = "rex/" + directory.name
    print(f"Worktree {target} on {branch}", flush=True)
    prepare(root, target, branch, start, files)
    check_plan(target, args.change)
    run_loop(target, args.change, branch, start, github, args.rounds, choices, session=args.session)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, RuntimeError,
            subprocess.TimeoutExpired, KeyboardInterrupt) as error:
        sys.exit(f"Stopped. Inspect the run before retrying. {error}")
