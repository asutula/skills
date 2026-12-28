# Verify PR-loop archives in Starter v3 projects

## Why

Workmux can commit a synced archive without running any local checks when
the target has only the v3 runner. Its caller cannot insert a check between
archive and commit. A shared pass alone also leaves application behavior untested.

## What Changes

- **Breaking** for Starter targets. In `workmux-pr-loop`, require the v3 shared
  check followed by the target's applicable checks before the archive commit.
  Require an explicit check selection at archive time. Drop the retired runner
  entirely. Preserve prompt runs and ordinary OpenSpec projects.
- In `rex-agent-activity`, identify shared verification in role panes and
  the offline demo without implying that application tests passed.

## Impact

Extend `workmux-pr-loop` → `Archive in the reviewed PR`. Preserve
`Delegate an agreed OpenSpec plan`, `Independent OpenSpec review tasks`,
`Reviewer-owned GitHub threads`, `PR checks as coder feedback` and
`Review cycle`. Local checks cannot replace fresh reviews and GitHub checks.
Use the existing coder worktree described in `rex/workmux-targets`.

Extend `rex-agent-activity` → `Show agent activity`. Preserve
`Verify worker results independently` and `rex-run-overview` →
`Require evidence of completion` per `rex/worker-exits` and `rex/agent-reviews`.
`improve-rex-worker-diagnostics` owns outcome reporting and tool discovery.
Either can land first. Reconcile the shared classifier and tests after integration.

Publish this change before switching this repository to v3 in
`upgrade-starter-v3` so consumers can refresh the skills first. That
change owns contributor commands and CI. Neither change edits downstream copies.
