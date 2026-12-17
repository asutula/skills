"""Prepare a local OpenSpec change without staging the operator's edits."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys


def command(root, *args, data=None, timeout=120):
    result = subprocess.run(args, cwd=root, input=data, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=timeout)
    if result.returncode:
        message = (result.stderr or result.stdout).decode(errors="replace").strip()
        raise RuntimeError(f"{' '.join(args[:2])} exited {result.returncode}: {message}")
    return result.stdout


def git(root, *args):
    return command(root, "git", *args).decode().strip()


def check_plan(root, change, expected="ready"):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", change):
        raise ValueError("Use a local change name in kebab-case")
    folder = root / "openspec" / "changes" / change
    if not folder.is_dir() or folder.resolve() != folder:
        raise ValueError(f"Missing or linked change directory: {folder}")
    if (root / "openspec/workflow.py").is_file():
        command(root, sys.executable, "openspec/workflow.py", "check", change)
    info = json.loads(command(root, "openspec", "instructions", "apply",
                              "--change", change, "--json"))
    if ("lifecycleError" in info or info.get("state") != expected
            or Path(info["changeDir"]).resolve() != folder):
        raise ValueError(f"Expected {expected} for {folder}, got {info.get('state')}: "
                         f"{info.get('lifecycleError', info.get('instruction'))}")
    return info.get("progress", {})


def changed(root, *paths):
    tracked = command(root, "git", "diff", "--no-renames", "--name-only", "-z",
                      "HEAD", "--", *paths)
    new = command(root, "git", "ls-files", "--others", "--exclude-standard", "-z",
                  "--", *paths)
    return set((tracked + new).decode().split("\0")) - {""}


def prepare(root, target, branch, start, files):
    git(root, "worktree", "add", "-b", branch, str(target), start)
    for name in sorted(files):
        src, dest = root / name, target / name
        if src.resolve() != src or dest.resolve() != dest:
            raise ValueError(f"Refusing linked plan path: {name}")
        if not src.exists():
            dest.unlink()
        elif src.is_file():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
        else:
            raise ValueError(f"Expected a regular file: {name}")


def commit(root, branch, previous, files, title):
    if git(root, "branch", "--show-current") != branch or git(root, "rev-parse", "HEAD") != previous:
        raise ValueError("Worker changed branches or commits")
    actual = changed(root)
    if set(files) != actual:
        raise ValueError(f"File list differs from checkout: {sorted(actual ^ set(files))}")
    if not actual:
        return previous
    command(root, "git", "--literal-pathspecs", "add", "-A", "--", *sorted(actual))
    git(root, "commit", "-m", title)
    if git(root, "status", "--porcelain"):
        raise ValueError("Worktree changed during commit")
    return git(root, "rev-parse", "HEAD")
