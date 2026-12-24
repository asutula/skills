# Route independent OpenSpec reviews to the existing workmux team

## Why

A task can combine implementation checks and an independent review. Requiring the coder to complete both before opening a PR conflicts with the prohibition on worker delegation.

## What Changes

- Let the orchestrator assign the independent part of a task to an existing reviewer. Require evidence for the coder's work before publication and the reviewer's work before completion.
- Keep the task open through review. Include its completion in the archive and require fresh evidence on revisions.

## Impact

In `workmux-pr-loop`, refine `Delegate an agreed OpenSpec plan` to permit only explicitly assigned outstanding reviews at draft publication. Add `Independent OpenSpec review tasks`. Preserve the three approvals, checks, thread ownership, archive verification and plain prompt workflow. The existing worktrees described in `rex/workmux-targets` suffice. The active `improve-rex-worker-diagnostics` work targets a separate skill and can land independently.
