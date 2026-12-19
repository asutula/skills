"""Transfer a local OpenSpec proposal before opening the interactive coder."""

import json
import os
from pathlib import Path
import re
import shutil
import sys

from team import mux, note, require, run


def git(root, *args):
    return run("git", "--literal-pathspecs", *args, cwd=root)


def names(root, *args):
    return set(git(root, *args).split("\0")) - {""}


def change_path(name):
    require(re.fullmatch(r"[a-z][a-z0-9-]*", name) and name != "archive",
            "Use a local OpenSpec change name")
    return "openspec/changes/" + name


def instructions(root, name, action):
    path = root / change_path(name)
    require(path.resolve() == path and path.is_dir(), f"Missing or linked OpenSpec change {path}")
    if (root / "openspec/workflow.py").is_file():
        run(sys.executable, "openspec/workflow.py", "check", name, cwd=root)
    info = json.loads(run("openspec", "instructions", action, "--change", name, "--json", cwd=root))
    require("lifecycleError" not in info and info.get("changeName") == name,
            f"Check OpenSpec {action} instructions for {name}: {info.get('lifecycleError')}")
    if action == "apply":
        require(Path(info["changeDir"]).resolve() == path and info.get("state") in ("ready", "all_done"),
                f"Expected an apply-ready local change at {path}")
    return info


def index_entries(root, paths):
    if not paths:
        return set()
    return names(root, "ls-files", "--stage", "-z", "--", *sorted(paths))


def snapshot(root, path, base):
    """Identify exactly the paths that can be handed off and later restored."""
    folder = root / path
    require(folder.resolve() == folder and folder.is_dir(), f"Missing or linked change {path}")
    require(not git(root, "diff", "--name-only", base, "HEAD", "--", path),
            "Local and remote committed versions of the change differ")
    require(not git(root, "ls-files", "-u", "--", path), "Resolve plan conflicts first")
    staged = names(root, "diff", "--cached", "--name-only", "--no-renames", "-z", "HEAD", "--", path)
    edits = names(root, "diff", "--name-only", "--no-renames", "-z", "--", path)
    new = names(root, "ls-files", "-z", "--others", "--exclude-standard", "--", path)
    require(not staged.intersection(edits | new), "Plan has distinct staged and unstaged versions")
    # A staged deletion can leave an ignored replacement invisible to git diff.
    index = index_entries(root, staged)
    indexed = {entry.split("\t", 1)[1] for entry in index}
    require(not any(os.path.lexists(root / p) for p in staged - indexed),
            "A staged deletion still exists locally")
    changed = staged | edits | new
    require(changed, f"No pending files in {path}")
    files = {}
    for name in sorted(changed):
        item = root / name
        require(name.startswith(path + "/") and item.resolve() == item,
                f"Unsafe proposal path {name}")
        if item.exists():
            require(item.is_file() and item.stat().st_nlink == 1, f"Expected a regular file at {name}")
            files[name] = (item.read_bytes(), item.stat().st_mode & 0o111)
        else:
            files[name] = None
    return files, staged, new, index


def commit(root, message, parent):
    tree = git(root, "write-tree")
    git(root, "commit", "-m", message)
    require(git(root, "show", "-s", "--format=%P %T", "HEAD") == f"{parent} {tree}"
            and not git(root, "status", "--porcelain"), "Commit differs from verified checkout")
    return git(root, "rev-parse", "HEAD")


def transfer(directory, state):
    source, name = Path(state["root"]), state["change"]
    path, base = change_path(name), state["base_sha"]
    require(not any(k in os.environ for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
                                              "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY")),
            "Use a normal repository checkout without Git path overrides")
    original = snapshot(source, path, base)
    files, staged, new, index = original
    instructions(source, name, "apply")
    branch = "coder-" + directory.name
    receipt = json.loads(mux(state["team"], "add", branch, "--headless", "--json",
                             "--base", base, "--name", branch, "--local", "--no-hooks",
                             "--no-file-ops", "--config", str(directory / "layout.yaml")))
    root = Path(receipt["worktree_path"]).resolve()
    require(root != source and (root / path).resolve() == root / path
            and receipt["handle"] == branch and git(root, "branch", "--show-current") == branch
            and git(root, "rev-parse", "HEAD") == base and not git(root, "status", "--porcelain"),
            "Unexpected workmux checkout")
    note(directory, f"Preparing {branch} in {root}")
    # Headless add followed by open uses a temporary prompt outside the tree.
    # Keep the coder's results private without editing the shared Git excludes.
    scratch = root / ".workmux"
    scratch.mkdir(mode=0o700)
    (scratch / ".gitignore").write_text("*\n")
    run("git", "check-ignore", ".workmux/code-1.json", cwd=root)
    for filename, value in files.items():
        dest = root / filename
        require(dest.resolve() == dest, f"Linked destination {dest}")
        if value is None:
            dest.unlink()
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source / filename, dest)
    git(root, "add", "-A", "--", *files)
    require(index_entries(root, staged) == index, "Staged content or file modes differ")
    require(names(root, "diff", "--cached", "--no-renames", "--name-only", "-z") == set(files),
            "Staged paths differ from the pending proposal")
    info = instructions(root, name, "apply")
    require(info["state"] == "ready", "Expected open implementation tasks")
    run("openspec", "validate", name, "--type", "change", "--strict", cwd=root)
    if info["schemaName"] == "spec-driven" and (root / "openspec/acceptance.py").is_file():
        run(sys.executable, "openspec/acceptance.py", "scope", name, cwd=root)
    proposal = commit(root, f"Propose {name}", base)
    note(directory, f"Proposal {proposal} on {branch}")
    # Verify the Git blobs too. A filter or hook must not silently discard the source bytes.
    for filename, value in files.items():
        if value is not None:
            require(git(root, "rev-parse", f"HEAD:{filename}") ==
                    git(source, "hash-object", "--no-filters", "--", filename),
                    f"Committed content differs at {filename}")
    require(snapshot(source, path, base) == original, "Source changed during transfer. Inspect both copies")
    tracked = set(files) - new
    if tracked:
        git(source, "restore", "--source=HEAD", "--staged", "--worktree", "--", *sorted(tracked))
    for filename in new:
        item = source / filename
        require(item.resolve() == item and item.read_bytes() == files[filename][0],
                f"Source changed during cleanup at {filename}")
        item.unlink()
    parents = {p for filename in files for p in (source / filename).parents
               if p == source / path or source / path in p.parents}
    for parent in sorted(parents, key=lambda p: len(p.parts), reverse=True):
        if parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()
    state.update(head=proposal, proposal=proposal, coder_path=str(root), schema=info["schemaName"])


def verify(state, archive=False):
    root, name = Path(state["coder_path"]), state["change"]
    path = change_path(name)
    initial = state["proposal"]
    # Only checklist progress and acceptance observations may change in the agreed plan.
    changed = names(root, "diff", "--no-renames", "--name-only", "-z", initial, "HEAD", "--",
                    "openspec/changes", "openspec/specs", "openspec/workflow.py", "openspec/acceptance.py")
    tasks = f"{path}/tasks.md"
    require(changed <= {tasks, f"{path}/acceptance.jsonl"}, "Agreed OpenSpec plan changed")
    info = instructions(root, name, "apply")
    require(info["state"] == "all_done" and info["progress"]["remaining"] == 0
            and info["schemaName"] == state["schema"], "OpenSpec implementation is incomplete")
    def checklist(ref):
        return re.sub(r"(?m)^([-*+] +)\[[xX ]\]", r"\1[ ]", git(root, "show", f"{ref}:{tasks}"))
    require(checklist(initial) == checklist("HEAD"), "OpenSpec task definitions changed")
    run("openspec", "validate", name, "--type", "change", "--strict", cwd=root)
    if state["schema"] == "spec-driven" and (root / "openspec/acceptance.py").is_file():
        run(sys.executable, "openspec/acceptance.py", "check", name,
            *(["--archive"] if archive else []), cwd=root)


def assignment(state, role):
    name = state["change"]
    reference = f"Compare against the agreed plan in {state['proposal']}:{change_path(name)}."
    if role == "coder":
        restore = ("The orchestrator has staged a reversal of the archive. Preserve it. "
                   if state.get("reopened") else "")
        return f"""
{reference} {restore}Follow the repository's OpenSpec apply workflow for {name}.
Read the apply instructions and lifecycle actions. Implement the tasks, check them off as
verified, run project checks and record required acceptance evidence. On later turns
recheck affected scenarios and update evidence even if all tasks were checked off.
Do not change the agreed plan or task definitions. Report blocked for any necessary
scope change. Leave sync and archive to the orchestrator."""
    location = state.get("archive", change_path(name))
    return f"""
{reference} Inspect {location}, the implemented behavior, task completion and evidence
for each scenario. Check any archive and synced specifications against the original
requirements. Report scope conflicts to the caller instead of changing the agreement."""


def archive_instructions(state):
    return instructions(Path(state["coder_path"]), state["change"], "archive")


def archive(state):
    root, name, head = Path(state["coder_path"]), state["change"], state["head"]
    source = change_path(name)
    result = json.loads(run("openspec", "archive", name, "--yes", "--json", cwd=root))
    require("lifecycleError" not in result, "Archive lifecycle failed")
    receipt = result["archive"]
    label = receipt["archivedAs"]
    dest = f"openspec/changes/archive/{label}"
    require(receipt["change"] == name and re.fullmatch(r"\d{4}-\d{2}-\d{2}-" + name, label)
            and Path(receipt["path"]).resolve() == root / dest and not (root / source).exists(),
            "Could not verify the OpenSpec archive destination")
    deltas = names(root, "ls-tree", "-r", "--name-only", "-z", head, "--", source + "/specs")
    specs = [p.replace(source + "/", "", 1) for p in deltas if p.endswith("/spec.md")]
    targets = ["openspec/" + p for p in specs]
    require(not targets or receipt["specsUpdated"] is True, "OpenSpec did not sync specifications")
    if (root / "scripts/check.py").is_file():
        run(sys.executable, "scripts/check.py", cwd=root, timeout=1800)
    require(not git(root, "diff", "--cached", "--name-only"), "Unexpected staged archive edits")
    git(root, "add", "-A", "--", source, dest, *targets)
    tree = git(root, "write-tree")
    require(git(root, "rev-parse", f"{tree}:{dest}") == git(root, "rev-parse", f"{head}:{source}"),
            "Archived files differ from the approved change")
    require(not git(root, "diff", "--name-only") and not git(root, "ls-files", "--others",
            "--exclude-standard"), "Unexpected files after archive")
    revision = commit(root, f"Archive {name}", head)
    state["archive"] = dest
    return revision


def reopen(state):
    # Undo only our own archive in the coder worktree, keeping published history linear.
    root = Path(state["coder_path"])
    git(root, "revert", "--no-commit", state["head"])
    require(git(root, "write-tree") == git(root, "rev-parse", "HEAD^1^{tree}"),
            "Archive reversal did not restore the reviewed implementation")
    state.pop("archive")
    state["reopened"] = True
