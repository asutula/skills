"""Run the same repository checks locally and in CI."""

import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    print("+", shlex.join(args), flush=True)
    subprocess.run(args, cwd=ROOT, check=True)


def application_commands():
    config = ROOT / "scripts/app-tests.json"
    try:
        commands = json.loads(config.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ValueError(f"{config}: {error}") from error
    if not isinstance(commands, list):
        raise ValueError(f"{config}: expected an array of commands")
    for number, command in enumerate(commands, 1):
        if not isinstance(command, list) or not command:
            raise ValueError(f"{config}: command {number} must be a nonempty array")
        if not all(isinstance(arg, str) and "\0" not in arg for arg in command):
            raise ValueError(f"{config}: command {number} needs string arguments without null bytes")
        if not command[0].strip():
            raise ValueError(f"{config}: command {number} needs a program name")
    return commands


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-only", action="store_true", help="Run only the configured application tests")
    args = parser.parse_args()

    commands = application_commands()
    if not commands:
        print("No application tests configured in scripts/app-tests.json", flush=True)
    for command in commands:
        run(*command)
    if args.app_only:
        return

    instructions = ROOT / ".starter/agent-instructions.md"
    reference = "Read and follow [shared instructions](.starter/agent-instructions.md)."
    if reference not in (ROOT / "AGENTS.md").read_text().splitlines():
        raise ValueError(f"AGENTS.md must include this line: {reference}")
    if not instructions.is_file() or not instructions.read_text().strip():
        raise ValueError(f"Missing shared instructions at {instructions}")

    os.environ["OPENSPEC_TELEMETRY"] = "0"
    run(sys.executable, "-B", "openspec/change_links.py")
    for schema in ("spec-driven", "maintenance", "research"):
        run("openspec", "schema", "validate", schema)
    run("openspec", "validate", "--specs", "--strict")
    run("openspec", "validate", "--archived", "--strict")
    run(sys.executable, "-B", "scripts/check_knowledge.py")
    run(sys.executable, "-B", "openspec/check_contracts.py")
    if (ROOT / ".copier-answers.yml").is_file() or not (ROOT / "distribution/policy.yaml").is_file():
        return
    run(sys.executable, "-B", "scripts/test_checks.py")
    run(sys.executable, "-B", "scripts/test_knowledge.py")
    run(sys.executable, "-B", "scripts/test_guidance.py")
    run(sys.executable, "-B", "scripts/test_openspec_skills.py")
    run(sys.executable, "-B", "scripts/test_openspec_workflows.py")
    run(sys.executable, "-B", "openspec/tests/test_acceptance.py")
    run(sys.executable, "-B", "openspec/tests/test_contracts.py")
    run(sys.executable, "-B", "scripts/probe_presets.py")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
