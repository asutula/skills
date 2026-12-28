---
type: Procedure
title: Run and troubleshoot repository checks
description: "Run starter checks locally, migrate application CI and troubleshoot failures."
tags: [how-to]
generated: { by: agent/codex, at: "2026-12-27T23:41:19Z" }
status: stable
code_refs: [openspec/workflow.py, openspec/change_links.py, .starter/agent-instructions.md, .github/workflows/starter.yml, .starter/check.py, openspec/check_contracts.py]
sources:
  - resource: "Isolated mise install tests with optional shared locks, 2026-12-26"
    id: lock
    title: Shared tool lock resolution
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
  - resource: "Project owner, starter verification handoff, 2026-12-26"
    id: verification
    title: Verification ownership
  - resource: "Disposable Copier 9.19.1 upgrade from v2.3.0, 2026-12-26"
    id: upgrade
    title: Legacy project file preservation
  - resource: "https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches"
    id: protected-branches
    title: About protected branches
---

# Run and troubleshoot repository checks

From the project root with the shared tools on PATH, run
`python3 .starter/check.py`. See the setup in `README.md`.
The **Verify contracts and knowledge** job in
`.github/workflows/starter.yml` runs this command on pull requests, pushes
to `main`, merge groups and manual dispatch. To test a feature branch,
open a pull request or run the workflow manually. If your primary branch
has another name, adjust the push filter. Copier maintains both files. The job
installs only the OpenSpec and OKF pins in `.mise/conf.d/starter.toml`
outside the checkout.[^verification]

If you commit `.mise/mise.lock`, the job uses `mise install --locked` with
that file. If a shared tool or its Linux x64 resolution is missing, refresh
the lock with `mise lock`, review the changes and commit the updated lock.
Projects without a shared lock use the version pins alone. The root
application lock and tool configuration stay outside this install.[^lock]

A pass covers the shared instructions reference, local documentation links,
OpenSpec schemas, specs and archives, contract history, acceptance record
consistency and knowledge checks. Run application tests and builds separately.
A green job cannot establish that the tests ran or the application works.

## Add application tests

The project owns its test commands, builds, toolchains, CI workflows, jobs,
triggers, required checks and any local command that runs everything.[^verification]

1. Follow the project's verification instructions. Document local setup
   and commands in project-owned files such as `README.md` and `AGENTS.md`.
2. Run the relevant tests and builds. Add new suites and their dependencies
   to project CI. Use distinct job names and confirm a failing assertion
   fails the intended job in a disposable branch.
3. Link behavioral tests to scenario IDs and record observed results
   following `openspec/acceptance.md`. Keep routine regression results in
   the test logs. After archive, rerun shared and applicable project checks.

## Migrate from the application registry

**Breaking change.** Before updating a project using `scripts/check.py`,
plan the following manual steps. The old required status might be the only
application gate.[^verification]

1. Inventory every command in `scripts/app-tests.json`, setup and services
   in `.github/workflows/checks.yml`, callers of the runner and `--app-only`,
   and any contracts promising that interface. Check triggers, branch rules,
   merge queues and required workflows. Resolve any existing use of the new
   managed paths before updating.
2. Move application commands and setup into project CI with distinct job
   names. While the old gate is still active, compare suite coverage and
   triggers, observe passes and deliberate failures, and require the new
   application statuses where needed. Confirm a failure blocks merging.
3. Commit that coverage first. On a clean branch, update with Copier and
   inspect the diff before pushing. With Copier 9.19.1 upgrading from
   v2.3.0, the old runner is removed. The customized workflow and registry
   survive but the new runner ignores the registry. Check for conflicts
   and compare with Git history before removing anything.[^upgrade]
4. In the same update, remove or rewrite the old job and all old callers.
   Keep exactly one **Verify contracts and knowledge** job, supplied by
   `starter.yml`. Retire the registry once every command is accounted for.
   Update project instructions, contracts, local scripts and README manually.
5. Search project knowledge for the retired runner, registry and any
   renamed workflows. Include frontmatter and any other paths you changed.

   ```sh
   git grep -nF -e scripts/check.py -e scripts/app-tests.json -e .github/workflows/checks.yml -- knowledge/
   ```

   [Update the affected project concepts](maintain-knowledge.md#write-and-check).
   In `code_refs`, point to the files that now implement each procedure
   and remove obsolete paths. Update the prose too. Leave shared guidance
   and historical log entries intact. Run `python3 scripts/check_knowledge.py`
   and resolve missing paths before completing the migration.[^upgrade]
6. Review changed workflow instructions for active work. Run both kinds of
   checks locally. Verify the expected statuses on the update PR and any
   merge queue, including rules tied to specific workflows. Hold the merge
   if coverage is missing, duplicated or ambiguous.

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
in `python3 .starter/check.py`. It reports the file, line, destination and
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

Decide which application jobs and shared checks must pass. To require the
shared job after its first run, add **Verify contracts and knowledge**
to the target branch's [required status checks](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches#require-status-checks-before-merging).
Confirm a pull request with a failing check cannot merge. Each repository
created from the starter needs its own branch rule or an inherited organization rule.[^protected-branches]

[^verification]: Project owner, starter verification handoff, 2026-12-26.

[^upgrade]: Disposable Copier 9.19.1 upgrade from v2.3.0, 2026-12-26.

[^protected-branches]: GitHub, About protected branches.

[^change-links]: OpenSpec 2.4.1 archive and spec merge exercise, 2026-12-19.

[^link-integrity]: Local link validation and archived reference repair in disposable checkouts, 2026-12-19.

[^finish]: Project owner, completion and archive policy, 2026-12-19.

[^overlap]: Concurrent export proposals and baseline change exercise with OpenSpec 2.4.1, 2026-12-19.

[^lock]: Isolated mise install tests with optional shared locks, 2026-12-26.
