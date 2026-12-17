"""Check OKF integrity, the subject indexes and the starter's editorial conventions."""

import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "knowledge"
FORMS = {"tutorial", "how-to", "reference", "explanation"}
DECISIONS = {
    "proposed": "draft",
    "accepted": "stable",
    "superseded": "deprecated",
    "reversed": "deprecated",
}


def okf(*args):
    run = subprocess.run(
        ["okf", *args, "--json"], cwd=ROOT, capture_output=True, text=True
    )
    if run.returncode:
        sys.exit(run.stderr.strip() or run.stdout.strip() or "OKF failed")
    return json.loads(run.stdout)


def check_snapshot(document, resource):
    if not resource.startswith("sources/"):
        return
    target = ROOT / resource
    try:
        valid = (".." not in target.parts and target.resolve().is_relative_to(ROOT / "sources")
                 and target.is_file())
    except (OSError, RuntimeError, ValueError):
        valid = False
    if not valid:
        yield f"{document.relative_to(ROOT)}: expected a file inside sources/ for {resource!r}"


def check_spec_sources():
    for folder in ("specs", "changes"):
        for path in (ROOT / "openspec" / folder).rglob("*.md"):
            text = path.read_text(encoding="utf-8")
            if "sources/" not in text:
                continue
            prose = re.sub(r"^(`{3,}|~{3,}).*?^\1[ \t]*$", "", text, flags=re.M | re.S)
            for resource in re.findall(r"^Source `(sources/[^`\n]+)`", prose, re.M):
                yield from check_snapshot(path, resource)


def check_metadata(count):
    seen = set()
    for status in ("draft", "stable", "deprecated"):
        matches = okf(
            "search", "--filter", f"status={status}", "knowledge",
            "--scope", "project", "--limit", str(max(count, 1)),
        )
        for concept in matches or []:
            name = concept["concept_id"]
            seen.add(name)
            path = BUNDLE / f"{name}.md"
            if "sources/" in path.read_text(encoding="utf-8").partition("\n---")[0]:
                details = okf("show", name, "knowledge")
                for source in details.get("sources") or []:
                    yield from check_snapshot(path, source["resource"])
            tags = set(concept.get("tags") or [])
            if len(tags & FORMS) != 1:
                yield f"{name}: choose exactly one Diátaxis tag"
            if concept["type"] == "Decision":
                states = [DECISIONS[tag] for tag in tags if tag in DECISIONS]
                if "explanation" not in tags or states != [status]:
                    yield f"{name}: check the decision state, status and explanation tag"
    if len(seen) != count:
        yield "Every concept needs an OKF status of draft, stable or deprecated"


def check_indexes():
    listings = {BUNDLE: set()}
    for path in BUNDLE.rglob("*.md"):
        folder = path.parent
        if path.name not in {"index.md", "log.md"}:
            listings.setdefault(folder, set()).add(path.name)
        while folder != BUNDLE:
            listings.setdefault(folder, set())
            listings.setdefault(folder.parent, set()).add(f"{folder.name}/index.md")
            folder = folder.parent
    for directory, expected in sorted(listings.items()):
        index = directory / "index.md"
        if not index.is_file():
            yield f"Missing {index.relative_to(ROOT)}"
            continue
        links = {str(Path(target)) for target in re.findall(
            r"\]\(([^)]+\.md)\)", index.read_text(encoding="utf-8")
        ) if "://" not in target}
        for target in sorted(expected - links):
            yield f"{index.relative_to(ROOT)}: missing link to {target}"
        for target in sorted(links):
            if not (directory / target).is_file():
                yield f"{index.relative_to(ROOT)}: broken link to {target}"


def main():
    report = okf("validate", "knowledge", "--strict", "--drift", "--stale")
    count = report["concept_count"]
    issues = [*report["warnings"], *check_indexes(), *check_metadata(count), *check_spec_sources()]
    if issues:
        sys.exit("\n".join(issues))
    print(f"Project knowledge checked: {count} concepts")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"Knowledge check failed: {error}")
