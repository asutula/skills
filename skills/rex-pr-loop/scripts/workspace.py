"""Prepare a local OpenSpec change without staging the operator's edits."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


# Git hooks export repository paths that take precedence over the child's cwd.
# Keep transport, authentication and URL configuration for origin validation.
REPOSITORY_ENV = {
    "GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_IMPLICIT_WORK_TREE",
    "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_QUARANTINE_PATH", "GIT_PREFIX", "GIT_NAMESPACE", "GIT_SHALLOW_FILE",
    "GIT_GRAFT_FILE", "GIT_REPLACE_REF_BASE", "GIT_CONFIG",
}


def worktree_env():
    return {key: value for key, value in os.environ.items() if key not in REPOSITORY_ENV}


def command(root, *args, data=None, timeout=120):
    result = subprocess.run(args, cwd=root, env=worktree_env(), input=data, stdout=subprocess.PIPE,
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
    return info


HOSTED = re.compile(r"^(?:\d+(?:\.\d+)*\s+)?\[hosted-ci\](?:\s+|$)")


class Checklist:
    """Only the operator's original CI tasks can survive a coder turn unchecked."""

    def __init__(self, root, change):
        self.root = root
        self.change = change
        self.path = root / "openspec" / "changes" / change / "tasks.md"
        info = check_plan(root, change)
        self.progress = info["progress"]
        tasks = info["tasks"]
        self.identities = self._identities(tasks)
        self.marked = [task["description"] for task in tasks if HOSTED.match(task["description"])]
        self.pending = [i for i, task in enumerate(tasks)
                        if not task["done"] and HOSTED.match(task["description"])]
        self.evidence = None
        self._check_source(tasks)

    @staticmethod
    def _identities(tasks):
        return [(task.get("sourcePath"), task["description"]) for task in tasks]

    def _check_source(self, tasks):
        for index in self.pending:
            task = tasks[index]
            if (task.get("sourcePath") != str(self.path) or not task.get("line")
                    or self.path.resolve() != self.path or self.path.stat().st_nlink != 1):
                raise ValueError("Hosted CI needs OpenSpec line locations in a regular tasks.md")

    def verify(self, decision):
        expected = "awaiting_ci" if self.pending else "ready"
        if decision != expected:
            raise ValueError(f"Expected coder decision {expected}, got {decision}")
        info = check_plan(self.root, self.change, "ready" if self.pending else "all_done")
        tasks = info["tasks"]
        if self._identities(tasks) != self.identities:
            raise ValueError("OpenSpec tasks changed during the run. Review the plan before retrying.")
        if ([i for i, task in enumerate(tasks) if not task["done"]] != self.pending
                or info["progress"]["remaining"] != len(self.pending)):
            raise ValueError("Only the original pending [hosted-ci] tasks must be unchecked")
        self._check_source(tasks)
        if self.evidence and (self.path.resolve() != self.path
                              or self.evidence not in self.path.read_text().splitlines()):
            raise ValueError("Hosted CI evidence changed during the run")
        return tasks

    def record(self, head, link, count):
        tasks = self.verify("awaiting_ci")
        lines = self.path.read_bytes().decode().splitlines(keepends=True)
        for index in self.pending:
            task = tasks[index]
            pos = task["line"] - 1
            if not 0 <= pos < len(lines) or not re.fullmatch(
                    r"[-*+] +\[ \] +" + re.escape(task["description"]), lines[pos].strip()):
                raise ValueError(f"Unexpected hosted CI task at {self.path}:{pos + 1}")
            lines[pos] = lines[pos].replace("[ ]", "[x]", 1)
        newline = "\r\n" if lines[0].endswith("\r\n") else "\n"
        self.evidence = f"Hosted CI passed for {head}. [GitHub checks]({link}) ({count} passed)."
        updated = "".join(lines).rstrip("\r\n") + newline * 2 + self.evidence + newline
        self.path.write_bytes(updated.encode())
        self.pending.clear()
        self.verify("ready")
        return str(self.path.relative_to(self.root))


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
