"""Verify shared instructions, documentation, contracts and knowledge."""

import argparse
import os
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    print("+", shlex.join(args), flush=True)
    subprocess.run(args, cwd=ROOT, check=True)


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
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


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
