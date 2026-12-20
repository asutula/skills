"""Start a preset change and detect instruction changes before resumption."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from change_links import check_links

ROOT = Path(__file__).resolve().parent
PRESETS = {"behavioral": "spec-driven", "maintenance": "maintenance", "research": "research"}
REQUIRED = {"apply": ["review-contract"], "archive": ["check-acceptance", "check-knowledge"]}


def run_openspec(*args, cwd):
    return subprocess.run(["openspec", *args, "--json"], cwd=cwd, capture_output=True, text=True)


def openspec(*args, cwd=ROOT.parent):
    process = run_openspec(*args, cwd=cwd)
    if process.returncode:
        raise ValueError(process.stderr.strip() or process.stdout.strip())
    result = json.loads(process.stdout)
    if isinstance(result, dict) and "lifecycleError" in result:
        raise ValueError(str(result["lifecycleError"]))
    return result


def verify_actions(label, phase, actions):
    expected = [(name, "auto") for name in REQUIRED[phase]]
    if [(a["id"], a["mode"]) for a in actions][:len(expected)] != expected:
        raise ValueError(f"{label}: expected {phase} checks {expected} before project actions")


def check_collection():
    if openspec("instructions", "create").get("preset") != "behavioral":
        raise ValueError("openspec/config.yaml must link behavioral first")
    collection = openspec("lifecycle", "actions")
    presets = {}
    for preset in collection.get("presets", []):
        if "error" in preset:
            raise ValueError(str(preset["error"]))
        presets[preset["name"]] = preset["hooks"]
    if set(presets) != set(PRESETS):
        raise ValueError(f"Expected local presets {list(PRESETS)} in openspec/config.yaml")
    for name, hooks in presets.items():
        path = ROOT / "presets" / f"{name}.yaml"
        if not path.is_file():
            raise ValueError(f"Missing local preset {path}")
        actions = {h["hook"]: h["actions"] for h in hooks}
        for phase in REQUIRED:
            verify_actions(name, phase, actions.get(f"change.{phase}.before", []))


def policy(name, cwd=ROOT.parent):
    info = openspec("instructions", "apply", "--change", name, cwd=cwd)
    preset = info.get("preset")
    if preset not in PRESETS or PRESETS[preset] != info["schemaName"]:
        raise ValueError(f"{name}: expected an approved preset and its schema. Do not use --schema.")
    verify_actions(name, "apply", info.get("lifecycle", {}).get("before", []))
    archive = openspec("instructions", "archive", "--change", name, cwd=cwd)
    verify_actions(name, "archive", archive.get("lifecycle", {}).get("before", []))
    return info


def inputs(info):
    files = [ROOT / "config.yaml", ROOT / "presets" / (info["preset"] + ".yaml"),
             ROOT.parent / "AGENTS.md", ROOT.parent / ".starter/agent-instructions.md",
             ROOT / "acceptance.md"]
    for directory in (ROOT / "schemas" / info["schemaName"], ROOT / "skills"):
        files.extend(p for p in directory.rglob("*") if p.is_file())
    return {str(p.relative_to(ROOT.parent)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(files)}


def baseline(path):
    entries = path.read_text().splitlines()
    if not entries:
        raise ValueError(f"{path}: empty workflow baseline")
    for index, line in enumerate(entries):
        entry = json.loads(line)
        if not isinstance(entry, dict) or not isinstance(entry.get("inputs"), dict):
            raise ValueError(f"{path}:{index + 1}: invalid workflow inputs")
        if index or "by" in entry or "note" in entry:
            if not all(isinstance(entry.get(k), str) and entry[k].strip() for k in ("by", "note")):
                raise ValueError(f"{path}:{index + 1}: review needs a reviewer and impact note")
    return entry["inputs"]


def check_change(name):
    info = policy(name)
    path = ROOT / "changes" / name / "workflow.jsonl"
    if not path.is_file():
        raise ValueError(f"{name}: missing workflow baseline. Inspect the instructions and run review.")
    previous = baseline(path)
    current = inputs(info)
    changed = sorted(k for k in current.keys() | previous.keys() if current.get(k) != previous.get(k))
    if changed:
        raise ValueError(f"{name}: workflow changed in {', '.join(changed)}. "
                         "Review the diff and remaining tasks before running workflow.py review.")
    check_links(path.parent)
    return info


def record(name, reviewer=None, note=None):
    path = ROOT / "changes" / name / "workflow.jsonl"
    entry = {"at": datetime.now(timezone.utc).isoformat(), "inputs": inputs(policy(name))}
    if reviewer is not None:
        if not reviewer.strip() or not note.strip():
            raise ValueError("Identify the reviewer and the effect on pending work")
        if path.exists():
            baseline(path)
        entry.update(by=reviewer, note=note)
    with path.open("a" if reviewer else "x") as stream:
        print(json.dumps(entry), file=stream)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    new = commands.add_parser("new", help="Create a change and capture its instruction baseline")
    new.add_argument("name")
    new.add_argument("--preset", choices=PRESETS, default="behavioral")
    commands.add_parser("check").add_argument("name")
    review = commands.add_parser("review", help="Record a completed review of changed instructions")
    review.add_argument("name")
    review.add_argument("--by", required=True)
    review.add_argument("--note", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9-]*", args.name):
        parser.error("Expected a local change name")
    check_collection()
    if args.action == "new":
        subprocess.run(["openspec", "new", "change", args.name, "--preset", args.preset],
                       cwd=ROOT.parent, check=True)
        record(args.name)
    elif args.action == "review":
        record(args.name, args.by, args.note)
    check_change(args.name)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"Workflow check failed: {error}")
