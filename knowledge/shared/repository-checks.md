---
type: Procedure
title: Run and troubleshoot repository checks
description: "Run the CI checks locally, investigate failures and require a passing check on GitHub."
tags: [how-to]
generated: { by: agent/codex, at: "2026-12-20T05:22:57Z" }
status: stable
code_refs: [openspec/workflow.py, openspec/change_links.py, .starter/agent-instructions.md, .github/workflows/checks.yml, scripts/check.py, scripts/app-tests.json, openspec/check_contracts.py]
sources:
  - resource: "Concurrent export proposal tests with OpenSpec 2.4.1, 2026-12-19"
    id: overlap
    title: Concurrent changes to the same requirement
  - resource: "Project owner, completion and archive policy, 2026-12-19"
    id: finish
    title: Finishing OpenSpec changes
  - resource: "Local link validation and archived reference repair in disposable checkouts, 2026-12-19"
    id: link-integrity
    title: Local documentation link checks
  - resource: "OpenSpec 2.4.1 archive and spec merge exercise, 2026-12-19"
    id: change-links
    title: OpenSpec archive and spec merge exercise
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

## Keep change references stable

OpenSpec moves the change into a dated archive. It also copies requirements
from deltas into the current specs. Write references that survive both moves.[^change-links]

| Target | Example in a change |
| --- | --- |
| OKF concept | `exercise-app/backend` |
| Requirement | `admin/exercise-drafts` → `Save a draft` |
| Scenario or change | `DRAFT-01` or `save-exercise-drafts` |
| Repository file | `openspec/acceptance.md` |
| Retained source | `sources/2026-12-12/handoff.md`, §3 |

Use normal links for external URLs. Outside spec deltas, a relative
Markdown link may point within the same change. For example, in `tasks.md`
you can link to a sibling design note.

```markdown
See [Design](design.md).
```

Keep relative links out of spec deltas, even links to siblings or local
headings. For an unsafe link, replace it with the appropriate reference
above and rerun `python3 openspec/workflow.py check <name>`. The workflow
checks that local targets and Markdown headings exist and that references
will survive archive.

## Check local links

Run `python3 openspec/change_links.py` for the offline link check included
in `python3 scripts/check.py`. It reports the file, line, destination and
reason for each broken link, image or link definition. Fix the path or
heading and rerun the check. Confirm the destination still means what the
author intended.[^link-integrity]

- Check tracked and nonignored Markdown across the repository, including
  knowledge, active changes, archives, published specs and project guides.
  Keep original material under `sources/` unchanged. The check skips its
  contents, code examples and external URLs.
- Existing archived links can point outside the change. If a move broke
  one, verify the intended target and repair the destination. Preserve
  historical claims, spec deltas and acceptance evidence.
- The README and OKF concepts can keep their usual relative links.
  For active changes, also run the workflow check above.

## Reconcile overlapping changes

Run `python3 openspec/check_contracts.py` to see which active deltas touch
the same requirement. Acceptance scope and the pre-archive acceptance check
also warn about overlaps involving the selected change. A warning names
the capability, heading and changes, including removals and both ends of
renames. Shared targets can be compatible. The checks cannot see proposals
on other branches or recognize the same promise under different headings.[^overlap]

1. Compare the published behavior with each relevant proposal and delta,
   including known work outside this checkout. Read scenarios from the
   caller's perspective. Check for missing obligations and conflicting
   outcomes even if no warning appeared.
2. Follow **Reconcile behavioral requirements** in
   `.starter/agent-instructions.md`. Record scope and ordering in the
   selected proposal's **Impact**. Leave unrelated work alone.
3. After integration or publication of a prerequisite, compare again.
   Update the selected delta and tests against the current spec, then
   rerun scope and reverify affected scenarios before archive.

For example, if two changes each replace the default CSV export, one
with PDF and another with JSON, ask which default callers should receive.
Publishing them in sequence would silently discard the first decision.
If the intent is to support both formats, specify how callers select
one and which default applies. Keep conflicting work active until resolved.

## Resolve a completed checklist warning

A change can show as complete in `openspec list` while its files remain
active. Until archive, behavioral deltas are still proposals and future
workflow updates can require another impact review. The warning leaves
the checkout unchanged and does not fail the checks.[^finish]

When working on the named change, follow **Finish a change** in
`.starter/agent-instructions.md`. Agents continue through archive once
the required checks and reviews pass, without a separate approval prompt.
If someone needs to review the work first, say “Stop before archive” and
identify the review. Leave the change active and report what remains.
After the hold clears, resume the same change even if every task is
already checked. Run the checks again after archive.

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

[^change-links]: OpenSpec 2.4.1 archive and spec merge exercise, 2026-12-19.

[^link-integrity]: Local link validation and archived reference repair in disposable checkouts, 2026-12-19.

[^finish]: Project owner, completion and archive policy, 2026-12-19.

[^overlap]: Concurrent export proposals and baseline change exercise with OpenSpec 2.4.1, 2026-12-19.
