"""Transfer a local OpenSpec proposal before opening the interactive coder."""

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from team import REVIEWERS, mux, note, require, run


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


def review_tasks(entries):
    """The orchestrator selects the independent clauses from OpenSpec's task list."""
    tasks = {}
    for key, role, clause in entries:
        owners = tasks.setdefault(key, {})
        require(role in REVIEWERS and role not in owners and clause.strip(),
                f"Expected a unique task ID and reviewer pair with a review clause: {key} {role}")
        owners[role] = " ".join(clause.split())
    return tasks


def pending_reviews(state, info):
    tasks = {t["id"]: t for t in info["tasks"] if not t["done"]}
    for key, owners in state.get("review_tasks", {}).items():
        task = tasks.get(key)
        require(task and Path(task["sourcePath"]) == Path(info["changeDir"]) / "tasks.md"
                and all(text in " ".join(task["description"].split()) for text in owners.values()),
                f"Expected open OpenSpec task {key} with the exact assigned review clause")
    return tasks


def assigned(state, role):
    return {key for key, owners in state.get("review_tasks", {}).items()
            if role == "coder" or role in owners}


def check_evidence(state, role, result):
    expected = assigned(state, role)
    evidence = result.get("task_evidence", {})
    require(isinstance(evidence, dict) and evidence.keys() == expected
            and all(isinstance(value, str) and value.strip() for value in evidence.values()),
            f"Expected private task_evidence from {role} for exactly {sorted(expected)}")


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
    starter = starter_project(source)
    if starter:
        workflow_script(source)
        regular_file(source, path + "/workflow.jsonl")
    pending_reviews(state, instructions(source, name, "apply"))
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
    require(starter_project(root) == starter, "Starter installation differs in the coder checkout")
    if starter:
        workflow_script(root)
        regular_file(root, path + "/workflow.jsonl")
    info = instructions(root, name, "apply")
    require(info["state"] == "ready", "Expected open implementation tasks")
    pending_reviews(state, info)
    run("openspec", "validate", name, "--type", "change", "--strict", cwd=root)
    if info["schemaName"] == "spec-driven" and (root / "openspec/acceptance.py").is_file():
        run(sys.executable, "openspec/acceptance.py", "scope", name, cwd=root)
    proposal = commit(root, f"Propose {name}", base)
    if starter:
        log = path + "/workflow.jsonl"
        baseline = blob(root, proposal, log)
        require(baseline.endswith(b"\n") and baseline == regular_file(root, log),
                "Expected an intact workflow.jsonl baseline ending in a newline")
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
    state.update(head=proposal, proposal=proposal, coder_path=str(root), schema=info["schemaName"],
                 starter=starter)


def regular_file(root, path):
    item = root / path
    require(item.resolve() == item and item.is_file() and item.stat().st_nlink == 1
            and not item.stat().st_mode & 0o111, f"Expected a regular non-executable file at {path}")
    return item.read_bytes()


def blob(root, ref, path):
    require(git(root, "ls-tree", ref, "--", path).startswith("100644 blob "),
            f"Expected a regular non-executable file at {ref}:{path}")
    # team.run strips whitespace and normalizes newlines. History must match exactly.
    return subprocess.check_output(["git", "cat-file", "blob", f"{ref}:{path}"], cwd=root)


def workflow_script(root):
    script = root / "openspec/workflow.py"
    require(script.resolve() == script and script.is_file(), "Missing or linked openspec/workflow.py")
    return script


def review_entries(data):
    error = "Expected complete Starter workflow.jsonl review records"
    require(not data or data.endswith(b"\n"), error)
    entries = []
    for line in data.split(b"\n")[:-1]:
        entry = json.loads(line.decode("utf-8"))
        require(isinstance(entry, dict) and entry.keys() == {"at", "inputs", "by", "note"}
                and all(isinstance(entry[k], str) and entry[k].strip() for k in ("at", "by", "note"))
                and datetime.fromisoformat(entry["at"]).tzinfo is not None, error)
        inputs = entry["inputs"]
        require(isinstance(inputs, dict) and inputs and all(
            path.strip() and isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)
            for path, value in inputs.items()), error)
        entries.append(entry)
    return entries


def workflow_history(state, *, committed):
    root = Path(state["coder_path"])
    log = change_path(state["change"]) + "/workflow.jsonl"
    # An archive reversal restores the active plan from the archive commit's parent.
    published = state["head"] + ("^" if state.get("reopened") else "")
    original = blob(root, state["proposal"], log)
    prior = original if published == state["proposal"] else blob(root, published, log)
    current = regular_file(root, log)
    if committed:
        require(current == blob(root, "HEAD", log), "Workflow log differs from committed bytes")
    require(original.endswith(b"\n") and prior.startswith(original) and current.startswith(prior),
            "Preserve the proposal and published workflow.jsonl history")
    review_entries(current[len(original):])
    confirmed = state.get("workflow_digest", hashlib.sha256(original).hexdigest())
    require(hashlib.sha256(current).hexdigest() == confirmed,
            "Unconfirmed workflow.jsonl. Inspect the log and review instruction changes with the developer")
    script = workflow_script(root)
    require(git(root, "hash-object", "--no-filters", "--", str(script)) ==
            git(root, "rev-parse", state["proposal"] + ":openspec/workflow.py"),
            "Restore the agreed Starter workflow.py before review")
    return current


def review_workflow(state, by, note):
    """Explicit orchestrator action after the developer has reviewed the impact."""
    require(state.get("starter") and state["stage"].startswith("code-"),
            "Review workflow changes during a Starter code stage")
    require(by.strip() and note.strip(), "Identify the developer and impact on completed and pending work")
    root, name = Path(state["coder_path"]), state["change"]
    coder = state["team"]["members"]["coder"]
    require(root == Path(coder["path"]) and git(root, "branch", "--show-current") == coder["branch"],
            "Inspect the coder checkout before recording a workflow review")
    before = workflow_history(state, committed=False)
    run(sys.executable, "openspec/workflow.py", "review", name, "--by", by, "--note", note, cwd=root)
    current = regular_file(root, change_path(name) + "/workflow.jsonl")
    require(current.startswith(before), "Starter rewrote workflow history")
    entries = review_entries(current[len(before):])
    require(len(entries) == 1 and entries[0]["by"] == by and entries[0]["note"] == note,
            "Expected exactly the requested developer review")
    run(sys.executable, "openspec/workflow.py", "check", name, cwd=root)
    state["workflow_digest"] = hashlib.sha256(current).hexdigest()


def research_plan(root, text, *, proposal):
    """Separate only the final Starter evidence slot from the agreed checklist."""
    sections = re.split(r"(?m)^## Outcome[ \t]*$", text)
    if proposal and len(sections) == 1:
        return text
    require(len(sections) == 2, "Expected one final ## Outcome in research tasks.md")
    plan, outcome = sections
    outcome = outcome.strip()
    if proposal and (not outcome or re.fullmatch(r"<!--.*-->", outcome)):
        return plan.rstrip("\n")

    # Match Starter's check_research format even while independent reviews
    # leave the checklist open and Starter defers its own outcome check.
    if re.fullmatch(r"No durable finding: [^<\s].+", outcome):
        return plan.rstrip("\n")
    error = "Expected one OKF ID per line or 'No durable finding: <reason>' in ## Outcome"
    require(outcome, error)
    for line in outcome.splitlines():
        if not line.strip():
            continue
        concept = line.strip().removeprefix("- ").strip("`")
        require(re.fullmatch(r"[\w-]+(?:/[\w-][\w.-]*)*", concept)
                and concept.split("/")[-1] not in {"index", "log"}, error)
        if not proposal:
            entry = git(root, "ls-tree", "HEAD", "--", f"knowledge/{concept}.md")
            require(entry.startswith(("100644 blob ", "100755 blob ")), f"Unknown research OKF concept {concept}")
    return plan.rstrip("\n")


def verify(state, archive=False):
    root, name = Path(state["coder_path"]), state["change"]
    path = change_path(name)
    initial = state["proposal"]
    changed = names(root, "diff", "--no-renames", "--name-only", "-z", initial, "HEAD", "--",
                    "openspec/changes", "openspec/specs", "openspec/workflow.py", "openspec/acceptance.py")
    tasks = f"{path}/tasks.md"
    research = state["schema"] == "research"
    findings = f"{path}/findings.md"
    allowed = {tasks}
    if not research:
        allowed.add(f"{path}/acceptance.jsonl")
    if research or state.get("starter"):
        allowed.add(findings)
        if findings in changed or os.path.lexists(root / findings):
            require(regular_file(root, findings) == blob(root, "HEAD", findings),
                    "findings.md differs from committed bytes")
    if state.get("starter"):
        workflow_history(state, committed=True)
        allowed.add(f"{path}/workflow.jsonl")
    require(changed <= allowed, "Agreed OpenSpec plan changed")
    info = instructions(root, name, "apply")
    expected = {} if archive else state.get("review_tasks", {})
    remaining = pending_reviews(state, info) if expected else {}
    require(info["schemaName"] == state["schema"] and remaining.keys() == expected.keys()
            and info["state"] == ("ready" if expected else "all_done")
            and info["progress"]["remaining"] == len(expected), "OpenSpec implementation is incomplete")

    def checklist(ref):
        text = git(root, "show", f"{ref}:{tasks}")
        if research:
            text = research_plan(root, text, proposal=ref == initial)
        return re.sub(r"(?m)^([-*+] +)\[[xX ]\]", r"\1[ ]", text)

    require(checklist(initial) == checklist("HEAD"), "OpenSpec task definitions changed")
    run("openspec", "validate", name, "--type", "change", "--strict", cwd=root)
    if state["schema"] == "spec-driven" and (
            state.get("starter") or (root / "openspec/acceptance.py").is_file()):
        run(sys.executable, "openspec/acceptance.py", "check", name,
            *(["--archive"] if archive else []), cwd=root)


def assignment(state, role):
    name = state["change"]
    reference = f"Compare against the agreed plan in {state['proposal']}:{change_path(name)}."
    if state.get("starter"):
        reference += f"""
Never edit workflow.jsonl or run workflow.py review or review-workflow. Only the
orchestrator may record an explicit developer review. For the active change run
python3 openspec/workflow.py check {name}. On drift, pause and report blocked with changed
instructions and their impact on completed and pending work. Resume the same turn
only after the orchestrator confirms validation. For an archive inspect the reviewed log."""
    if state.get("starter") or state["schema"] == "research":
        reference += """
Optional supporting findings.md belongs directly beside tasks.md as a regular,
non-executable file. Check it against the plan and all required evidence.
Only research may edit the final ## Outcome. Keep all acceptance and review gates."""
    if state["schema"] == "research":
        reference += """
Preserve the research question, purpose and task definitions. The final ## Outcome
in tasks.md must list verified OKF IDs, one per line, or 'No durable finding: <reason>'.
Check the evidence and references.
Research does not authorize implementation or contract changes."""
    routing = ""
    if state.get("review_tasks"):
        routing = f"""
Independent review clauses by OpenSpec task ID and workmux role (JSON):
{json.dumps(state["review_tasks"])}
These reviews belong to the existing workmux team. Never spawn or enlist another agent.
Keep task_evidence private and separate from public messages."""
        if role == "coder":
            routing += """
Leave those checkboxes OPEN for the orchestrator. Complete all other parts of each
task now, including tests and acceptance. Provide private task_evidence by ID for
your work or identify a review-only task. Report any unfinished implementation as
blocked. Do not wait for reviews or request permission to delegate."""
        else:
            routing += """
Expect the listed boxes open during implementation review and checked in the archive.
Verify the coder's portions now. Recheck your own clauses on every revision, including
the archive. Give private task_evidence only for IDs assigned to your role, with
specific observations, locations and gaps. Request changes for blockers. Report
blocked if unable to perform the review. Leave the checklist to the orchestrator."""
    if role == "coder":
        restore = ("The orchestrator has staged a reversal of the archive. Preserve it. "
                   if state.get("reopened") else "")
        return f"""
{reference} {restore}Follow the repository's OpenSpec apply workflow for {name}.
Read the apply instructions and lifecycle actions. Implement and verify your work,
run project checks and record required acceptance evidence. Check off verified tasks
except those reserved for independent review by the orchestrator. On later turns
recheck affected scenarios and update evidence even if all tasks were checked off.
Do not change the agreed plan or task definitions. Report blocked for any necessary
scope change. Leave sync and archive to the orchestrator.{routing}"""
    location = state.get("archive", change_path(name))
    return f"""
{reference} Inspect {location}, the implemented behavior, task completion and evidence
for each scenario. Check any archive and synced specifications against the original
requirements. Report scope conflicts to the caller instead of changing the agreement.{routing}"""


def archive_instructions(state):
    if state.get("starter"):
        workflow_script(Path(state["coder_path"]))
    return instructions(Path(state["coder_path"]), state["change"], "archive")


def complete_reviews(state):
    """Stage only the approved checkboxes, so archive hooks see a completed plan."""
    root, name = Path(state["coder_path"]), state["change"]
    pending = pending_reviews(state, instructions(root, name, "apply"))
    require(pending.keys() == state["review_tasks"].keys(), "Unexpected outstanding OpenSpec tasks")
    path = change_path(name) + "/tasks.md"
    tasks = root / path
    require(tasks.resolve() == tasks and tasks.stat().st_nlink == 1
            and git(root, "rev-parse", "HEAD") == state["head"] and not git(root, "status", "--porcelain"),
            "Inspect changes before completing reviews")
    lines = tasks.read_bytes().splitlines(keepends=True)
    for task in pending.values():
        i = task["line"] - 1
        require(0 <= i < len(lines) and re.match(rb"^[-*+] +\[ \] ", lines[i]),
                f"Check task {task['id']} before archive")
        lines[i] = lines[i].replace(b"[ ]", b"[x]", 1)
    tasks.write_bytes(b"".join(lines))
    git(root, "add", "--", path)
    require(git(root, "diff", "--cached", "--name-only") == path
            and git(root, "rev-parse", ":" + path) == git(root, "hash-object", "--no-filters", path),
            "Unexpected staged checklist")
    state["completed_tree"] = git(root, "write-tree")


def check_completion(state):
    root = Path(state["coder_path"])
    require(git(root, "rev-parse", "HEAD") == state["head"]
            and git(root, "write-tree") == state.get("completed_tree")
            and not git(root, "diff", "--name-only")
            and not git(root, "ls-files", "--others", "--exclude-standard"),
            "Reviewed checklist or worktree changed before archive")


def undo_completion(state):
    # Only undo the runner's exact staged checklist if CI failed before archive.
    check_completion(state)
    git(Path(state["coder_path"]), "restore", "--source=HEAD", "--staged", "--worktree",
        "--", change_path(state["change"]) + "/tasks.md")
    state.pop("completed_tree")


def starter_project(root):
    markers = (".starter/check.py", ".starter/agent-instructions.md", ".github/workflows/starter.yml")
    if any(os.path.lexists(root / path) for path in markers):
        return True
    answers = root / ".copier-answers.yml"
    return answers.is_file() and re.search(
        r"""(?m)^_src_path:[ \t]*['"]?(?:\S*[/:])?asutula/starter(?:\.git)?/?['"]?[ \t]*(?:#.*)?$""",
        answers.read_text()) is not None


def archive_checks(root, project_checks):
    """Resolve commands before claiming the stage. None means no selection was made."""
    commands = []
    if starter_project(root):
        script = ".starter/check.py"
        require((root / script).is_file() and (root / script).resolve() == root / script,
                f"Restore the missing or linked {script} in {root} before archive")
        require(project_checks is not None,
                "Select --project-check for each required command or confirm --no-project-checks")
        commands.append((sys.executable, script))
    for command in project_checks or ():
        require(not any(Path(os.path.normpath(arg)).parts[-2:] == ("scripts", "check.py")
                        for arg in command), "Retired runner. Select the project's own check instead")
        commands.append(command)
    return commands


def archive(state, commands):
    root, name, head = Path(state["coder_path"]), state["change"], state["head"]
    source = change_path(name)
    if state.get("review_tasks"):
        check_completion(state)
    expected = state.get("completed_tree", head)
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
    for command in commands:
        try:
            run(*command, cwd=root, timeout=1800)
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
            raise RuntimeError(f"Archive check {command} failed. Inspect the uncommitted archive "
                               f"in {root} before recovery. {error}") from error
    require(git(root, "rev-parse", "HEAD") == head, "HEAD changed during archive")
    require(not git(root, "diff", "--cached", "--name-only", expected), "Unexpected staged archive edits")
    git(root, "add", "-A", "--", source, dest, *targets)
    tree = git(root, "write-tree")
    require(git(root, "rev-parse", f"{tree}:{dest}") == git(root, "rev-parse", f"{expected}:{source}"),
            "Archived files differ from the approved change")
    require(not git(root, "diff", "--name-only") and not git(root, "ls-files", "--others",
            "--exclude-standard"), "Unexpected files after archive")
    revision = commit(root, f"Archive {name}", head)
    state.pop("completed_tree", None)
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
