Read and follow [shared instructions](.starter/agent-instructions.md).

# Project instructions

Run both checks from the repository root before completing a change and
again on the final tree after OpenSpec archive and spec sync.

- `python3 .starter/check.py` verifies shared instructions, links, contracts and knowledge.
- `python3 -m unittest discover -s tests -v` runs the offline skills suite with Git and OpenSpec on PATH.

Report both outcomes and any failures, including after archive. Keep skills
tests in the project-owned `.github/workflows/checks.yml`.
