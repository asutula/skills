"""Verify accepted behavior from the archive without editing the project."""

from collections import defaultdict
from pathlib import Path
import re
import shutil
import sys
import tempfile

from acceptance import ROOT, check, contract_change, requirements, scenario_ids, scope, warn_overlaps
from workflow import check_change, check_collection, openspec, policy

CHANGES = ROOT / "changes"
ARCHIVE = CHANGES / "archive"


def check_research(path):
    sections = re.split(r"^## Outcome\s*$", (path / "tasks.md").read_text(), flags=re.M)
    if len(sections) != 2 or not sections[1].strip():
        raise ValueError(f"{path.name}: missing research outcome")
    outcome = sections[1].strip()
    if re.fullmatch(r"No durable finding: [^<\s].+", outcome):
        return
    for line in outcome.splitlines():
        if not line.strip():
            continue
        concept = line.strip().removeprefix("- ").strip("`")
        if not re.fullmatch(r"[\w-]+(?:/[\w-][\w.-]*)*", concept):
            raise ValueError(f"{path.name}: expected one OKF ID per line or 'No durable finding: <reason>'")
        if concept.split("/")[-1] in {"index", "log"} or not (ROOT.parent / "knowledge" / f"{concept}.md").is_file():
            raise ValueError(f"{path.name}: unknown OKF concept {concept}")


def checklist_complete(info):
    progress = info["progress"]
    return progress["total"] > 0 and not progress["remaining"]


def behavioral(path, info, archived=False):
    schema = info["schemaName"]
    complete = checklist_complete(info)
    if archived and not complete:
        raise ValueError(f"{path.name}: archive requires a completed checklist")
    if schema == "spec-driven":
        return True
    if schema not in {"maintenance", "research"}:
        raise ValueError(f"{path.name}: unknown workflow {schema}")
    if (path / "specs").exists() or (path / "acceptance.jsonl").exists():
        raise ValueError(f"{path.name}: use spec-driven for contract changes")
    if complete and schema == "research":
        check_research(path)
    return False


def check_proposal(path, info, retired, proposed):
    name = path.name
    evidence = path / "acceptance.jsonl"
    if not (path / "specs").exists() and not (path / "tasks.md").exists() and not evidence.exists():
        print(f"{name}: planning, no contract yet")
        return ()
    affected, digest, targets = scope(name)
    for key, (spec, title, _) in affected.items():
        if key in retired:
            raise ValueError(f"{name}: retired ID {key} reused")
        if proposed.setdefault(key, (spec, title)) != (spec, title):
            raise ValueError(f"{name}: conflicting proposals for {key}")
    if checklist_complete(info):
        check(evidence, affected, digest)
    return targets


def check_active(retired):
    proposed = {}
    changes_by_requirement = defaultdict(set)
    for item in openspec("list")["changes"]:
        name = item["name"]
        path = CHANGES / name
        info = check_change(name)
        if behavioral(path, info):
            for target in check_proposal(path, info, retired, proposed):
                changes_by_requirement[target].add(name)
        else:
            openspec("validate", name, "--type", "change", "--strict")
        if checklist_complete(info):
            print(f"Warning: {name}: checklist complete, change still active. "
                  "Follow 'Finish a change' in .starter/agent-instructions.md or report the hold.")
    warn_overlaps(changes_by_requirement)


def archived_changes():
    with tempfile.TemporaryDirectory() as temp:
        project = Path(temp) / "openspec"
        project.mkdir()
        shutil.copytree(ROOT / "schemas", project / "schemas")
        shutil.copytree(ROOT / "presets", project / "presets")
        shutil.copy(ROOT / "config.yaml", project)
        for path in sorted(ARCHIVE.glob("*")):
            if not path.is_dir():
                continue
            name = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", path.name)
            if not re.fullmatch(r"[a-z][a-z0-9-]*", name):
                raise ValueError(f"Invalid archive name: {path.name}")
            active = project / "changes" / name
            shutil.copytree(path, active, symlinks=True)
            info = policy(name, temp)
            if behavioral(path, info, archived=True):
                deltas = openspec("show", name, "--type", "change", cwd=temp)["deltas"]
                yield path, name, deltas
            shutil.rmtree(active)


def replay():
    state = defaultdict(dict)
    retired = set()
    owners = {}
    pending = list(archived_changes())
    while pending:
        waiting = []
        for path, name, deltas in pending:
            try:
                affected, digest, updates = contract_change(name, deltas, state.__getitem__)
                check(path / "acceptance.jsonl", affected, digest, history=True)
            except ValueError as error:
                waiting.append((path, name, deltas))
                problem = f"{path.name}: {error}"
                continue
            for key, (spec, title, action) in affected.items():
                if key in retired:
                    raise ValueError(f"{path.name}: retired ID {key} reused")
                if key in owners and owners[key] != (spec, title):
                    raise ValueError(f"{path.name}: duplicate ID {key}")
                if action == "retire":
                    retired.add(key)
            for (spec, title), requirement in updates.items():
                if requirement is None:
                    del state[spec][title]
                else:
                    state[spec][title] = requirement
                    for key in scenario_ids(requirement):
                        owners[key] = (spec, title)
        if len(waiting) == len(pending):
            raise ValueError(problem)
        pending = waiting
    return state, retired


def main():
    check_collection()
    expected, retired = replay()
    ids = {item["id"] for item in openspec("list", "--specs")["specs"]}
    for spec in sorted(ids | expected.keys()):
        actual = requirements(spec)
        for title in sorted(actual.keys() | expected[spec].keys()):
            if actual.get(title) != expected[spec].get(title):
                raise ValueError(f"{spec}: {title} differs from accepted history. Check the delta and sync.")
    check_active(retired)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"Contract check failed: {error}")
