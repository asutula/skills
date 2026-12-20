"""Check a local OpenSpec change before its deltas are merged."""

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from workflow import check_change, openspec, run_openspec

ROOT = Path(__file__).resolve().parent
RESULTS = ("passed", "failed", "inconclusive", "exception")


def scenario_ids(requirement):
    result = set()
    for scenario in requirement["scenarios"]:
        name = scenario["name"]
        match = re.fullmatch(r"([A-Z][A-Z0-9]*-\d+)\s+\S.*", name)
        if not match:
            raise ValueError(f"Expected a scenario ID and title like 'EXP-01 Retry' in {name!r}")
        key = match[1]
        if key in result:
            raise ValueError(f"Duplicate scenario ID {key}")
        result.add(key)
    if not result:
        raise ValueError(f"No scenarios for {requirement['name']}")
    return result


@lru_cache(maxsize=None)
def requirements(spec):
    if not (ROOT / "specs" / spec / "spec.md").is_file():
        return {}
    items = openspec("show", spec, "--type", "spec")["requirements"]
    return {req["name"]: req for req in items}


def check_owners(affected):
    for path in (ROOT / "specs").rglob("spec.md"):
        text = path.read_text(encoding="utf-8")
        if not any(key in text for key in affected):
            continue
        spec = path.parent.relative_to(ROOT / "specs").as_posix()
        for name, requirement in requirements(spec).items():
            for key in scenario_ids(requirement) & affected.keys():
                if affected[key][:2] != (spec, name):
                    raise ValueError(f"{key} already belongs to {spec}: {name}")


def validate_new_specs(change):
    source = ROOT / "changes" / change / "specs"
    paths = (path.relative_to(source) for path in source.rglob("spec.md"))
    new_specs = [path for path in paths if not (ROOT / "specs" / path).is_file()]
    if not new_specs:
        return

    with tempfile.TemporaryDirectory() as preview:
        destination = Path(preview) / "openspec/changes/preview/specs"
        for path in new_specs:
            (destination / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / path, destination / path)
        openspec("archive", "preview", "--yes", cwd=preview)
        validation = run_openspec("validate", "--specs", "--strict", cwd=preview)

    if validation.returncode == 0:
        return
    errors = []
    for item in json.loads(validation.stdout or "{}").get("items", []):
        delta = source.relative_to(ROOT.parent) / item["id"] / "spec.md"
        for issue in item["issues"]:
            message = issue["message"]
            if issue["path"] == "overview":
                message = "Describe the caller's goal under ## Purpose in at least 50 characters."
            errors.append(f"{delta}: {message}")
    raise ValueError("\n".join(errors) or validation.stderr or validation.stdout)


def scope(change):
    openspec("validate", change, "--type", "change", "--strict")
    deltas = openspec("show", change, "--type", "change")["deltas"]
    affected, digest, updates = contract_change(change, deltas, requirements)
    check_owners(affected)
    validate_new_specs(change)
    return affected, digest, set(updates)


def warn_overlaps(changes_by_requirement):
    for (spec, title), names in sorted(changes_by_requirement.items()):
        if len(names) > 1:
            print(f"Warning: {spec} / {title} targeted by {', '.join(sorted(names))}. "
                  "Reconcile scope and publication order in proposal Impact before archive.")


def compare_active(change, targets):
    names = {target: {change} for target in targets}
    capabilities = {spec for spec, _ in targets}
    for item in openspec("list")["changes"]:
        other = item["name"]
        folder = ROOT / "changes" / other / "specs"
        if other == change or not any((folder / spec / "spec.md").is_file() for spec in capabilities):
            continue
        try:
            deltas = openspec("show", other, "--type", "change")["deltas"]
            _, _, updates = contract_change(other, deltas, requirements)
        except (KeyError, ValueError) as error:
            print(f"Warning: compare {change} with {other} manually. Could not read targets: {error}")
            continue
        for target in targets.intersection(updates):
            names[target].add(other)
    warn_overlaps(names)


def contract_change(change, deltas, baseline):
    affected = {}
    contract = []
    updates = {}
    for delta in deltas:
        spec, operation = delta["spec"], delta["operation"]
        target = delta["rename"] if operation == "RENAMED" else delta["requirement"]
        name = target["from"] if operation == "RENAMED" else target["name"]
        previous = baseline(spec).get(name)
        if operation == "ADDED" and previous:
            raise ValueError(f"{spec}: {name} already exists. Check before syncing specs.")
        if operation != "ADDED" and not previous:
            raise ValueError(f"{spec}: cannot find original requirement {name}")
        contract.append((spec, operation, previous, target))

        old = scenario_ids(previous) if previous else set()
        if operation == "RENAMED":
            new = old
            if target["to"] in baseline(spec):
                raise ValueError(f"{spec}: {target['to']} already exists")
            updates[spec, name] = None
            updates[spec, target["to"]] = {**previous, "name": target["to"]}
        elif operation == "REMOVED":
            new = set()
            updates[spec, name] = None
        else:
            new = scenario_ids(target)
            updates[spec, name] = target

        for key in sorted(old | new):
            if key in affected:
                raise ValueError(f"Duplicate scenario ID {key} in change")
            action = "retire" if key not in new else "verify"
            affected[key] = (spec, name, action)

    if not affected:
        raise ValueError("No behavioral scenarios found")
    snapshot = json.dumps([change, contract], sort_keys=True).encode()
    return affected, hashlib.sha256(snapshot).hexdigest(), updates


def validate_record(entry):
    if not isinstance(entry, dict) or entry.get("result") not in RESULTS:
        raise ValueError("Invalid acceptance result")
    ids = entry.get("scenarios")
    if not isinstance(ids, list) or not ids or not all(isinstance(i, str) for i in ids):
        raise ValueError("Expected a nonempty list of scenario IDs")
    fields = ["contract", "at", "revision", "environment", "by", "evidence"]
    fields.append("reason" if entry["result"] == "exception" else "method")
    for field in fields:
        if not isinstance(entry.get(field), str) or not entry[field].strip():
            raise ValueError(f"Missing {field} for {entry['result']}")
    when = datetime.fromisoformat(entry["at"].replace("Z", "+00:00"))
    if when.tzinfo is None or when > datetime.now(timezone.utc):
        raise ValueError("Use an ISO timestamp with timezone that is not in the future")
    return when


def record(path, args, affected, contract):
    unknown = set(args.scenarios) - affected.keys()
    if unknown:
        raise ValueError(f"Unknown scenario IDs: {', '.join(sorted(unknown))}")
    entry = {
        "scenarios": args.scenarios, "result": args.result, "contract": contract,
        "at": args.at or datetime.now(timezone.utc).isoformat(),
        "revision": args.revision, "environment": args.environment,
        "by": args.by, "evidence": args.evidence,
    }
    if args.result == "exception":
        entry["reason"] = args.reason
    else:
        entry["method"] = args.method
    validate_record(entry)
    with path.open("a", encoding="utf-8") as stream:
        print(json.dumps(entry, ensure_ascii=False), file=stream)


def check(path, affected, contract, revision=None, *, history=False):
    latest = {}
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    for number, line in enumerate(lines, 1):
        try:
            entry = json.loads(line)
            when = validate_record(entry)
        except ValueError as error:
            raise ValueError(f"{path.name}:{number}: {error}") from error
        for key in entry["scenarios"]:
            if entry["contract"] == contract and key not in affected:
                raise ValueError(f"{path.name}:{number}: unexpected scenario {key!r}")
            if key not in latest or when >= latest[key][0]:
                latest[key] = (when, entry)

    blocked = []
    for key in affected:
        status = "missing"
        details = ""
        if key in latest:
            entry = latest[key][1]
            status = entry["result"]
            if entry["contract"] != contract or (revision and entry["revision"] != revision):
                status = "stale"
            details = f" ({entry['revision']}, {entry['environment']}, {entry['by']})"
        if not history or status == "exception":
            print(f"{path.parent.name} / {key}: {status}{details}")
        if status not in ("passed", "exception"):
            blocked.append(f"{key}: {status}")
    if blocked:
        raise ValueError("Acceptance incomplete for " + ", ".join(blocked))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("scope").add_argument("change")
    check_parser = commands.add_parser("check")
    check_parser.add_argument("change")
    check_parser.add_argument("--revision", help="Require this exact build or revision")
    check_parser.add_argument("--archive", action="store_true", help="Require completed tasks")
    command = commands.add_parser("record")
    command.add_argument("change")
    command.add_argument("result", choices=RESULTS)
    command.add_argument("scenarios", nargs="+")
    command.add_argument("--by", required=True, help="Verifier or exception approver")
    command.add_argument("--revision", required=True)
    command.add_argument("--environment", required=True)
    command.add_argument("--evidence", required=True, help="Observation or durable evidence reference")
    detail = command.add_mutually_exclusive_group(required=True)
    detail.add_argument("--method", help="Verification mechanism")
    detail.add_argument("--reason", help="Reason for an authorized exception")
    command.add_argument("--at", help="ISO timestamp with timezone, defaults to now")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9-]*", args.change):
        parser.error("Expected a local change name")
    path = ROOT / "changes" / args.change / "acceptance.jsonl"
    if check_change(args.change)["preset"] != "behavioral":
        raise ValueError("Acceptance requires the behavioral preset")
    affected, contract, targets = scope(args.change)
    if args.command == "scope" or (args.command == "check" and args.archive):
        compare_active(args.change, targets)
    if args.command == "scope":
        for key, (spec, name, action) in affected.items():
            print(f"{key}: {action} — {spec} / {name}")
    elif args.command == "record":
        record(path, args, affected, contract)
    else:
        check(path, affected, contract, args.revision)
        if args.archive:
            progress = openspec("instructions", "apply", "--change", args.change)["progress"]
            if not progress["total"] or progress["remaining"]:
                raise ValueError("Complete the tracked tasks before archive")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError) as error:
        sys.exit(f"Acceptance check: {error}")
