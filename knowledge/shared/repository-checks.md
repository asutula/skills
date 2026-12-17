---
type: Procedure
title: Run and troubleshoot repository checks
description: "Run the CI checks locally, investigate failures and require a passing check on GitHub."
tags: [how-to]
generated: { by: agent/codex, at: "2026-12-16T23:41:40Z" }
status: stable
code_refs: [openspec/workflow.py, .starter/agent-instructions.md, .github/workflows/checks.yml, scripts/check.py, scripts/app-tests.json, openspec/check_contracts.py]
sources:
  - resource: "Local application test integration exercise, 2026-12-15"
    id: application-test-exercise
    title: Local application test integration exercise
  - resource: "https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches"
    id: protected-branches
    title: About protected branches
---

# Run and troubleshoot repository checks

Run `python3 scripts/check.py` from the project root after the setup in `README.md`.
Use a shell with the shared tools on PATH. With mise, use
`mise exec -- python3 scripts/check.py` as in CI. Application tests
run in your checkout. The starter also runs release tests. Generated
projects keep `.copier-answers.yml` and run only the shared checks and
their own application suites.

## Add application tests

1. Run your project's test command from the repository root. Choose a
   noninteractive command that exits unsuccessfully on a failed test.
2. Replace `[]` in `scripts/app-tests.json` with your command. Put each
   argument in its own string. For a Python project with a `tests` directory,
   use the following example.

   ```json
   [["python3", "-m", "unittest", "discover", "-s", "tests"]]
   ```

   For an npm project use `[["npm", "test"]]`. To run multiple suites, add
   one array per command. Use a project script for pipelines or special
   setup. Keep secrets out of arguments because the check log prints them.
3. Install the required runtimes and dependencies locally and add any missing
   setup steps to `.github/workflows/checks.yml` before the existing check
   step. Keep the test commands in the JSON file alone.
4. Run `python3 scripts/check.py --app-only`. Confirm the expected tests ran.
   Try a failing assertion in a disposable copy and confirm a nonzero exit.
   Restore the passing test and run `python3 scripts/check.py` for the same
   checks as CI.

For a new project without tests, leave the file as `[]`. Link behavioral
tests to scenario IDs and follow `openspec/acceptance.md` to record acceptance.[^application-test-exercise]
Routine regression results stay in the test logs.

## Resolve a failure

Run the failing command printed after `+` to isolate the issue.

- **Workflow** — keep the shared instructions reference in AGENTS.md.
  For active work, run `python3 openspec/workflow.py check <name>` and
  review any changed instructions before resuming.
- **Knowledge** — follow [the authoring guide](maintain-knowledge.md).
  A missing research outcome needs a valid concept ID or a reason in the
  format shown in the research task template.
- **Acceptance** — check the scenario ID and latest observation in the
  change's `acceptance.jsonl`. See `openspec/acceptance.md` for recording
  results. A plan may be unfinished. A completed behavioral checklist or
  archived change needs passing evidence or an authorized exception.
- **Published requirements** — compare the named requirement with the
  archived change. Restore a missing archive or correct an accidental
  edit. Introduce intended changes through the behavioral workflow.
  Keep archived deltas and evidence together. The check reconstructs
  accepted requirements from that history, starting with an empty project.
  Import existing contracts through an initial evidenced change.

Review evidence sources, revision applicability and exception authority
in the pull request. A successful consistency check cannot establish
whether a human approved an exception or a linked experiment actually ran.

## Require the check on GitHub

After the workflow has run on GitHub, add **Verify contracts and knowledge**
to the target branch's [required status checks](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches#require-status-checks-before-merging).
Confirm a pull request with a failing check cannot merge. Each repository
created from the starter needs its own branch rule or an inherited organization rule.[^protected-branches]

[^application-test-exercise]: Local application test integration exercise, 2026-12-15.

[^protected-branches]: GitHub, About protected branches.
