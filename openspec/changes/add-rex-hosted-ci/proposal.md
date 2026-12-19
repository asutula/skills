# Verify hosted CI during Rex review

## Why

A coder cannot verify hosted checks before the orchestrator pushes the branch. Requiring every OpenSpec checkbox before publication prevents a legitimate CI task from ever running.

## What Changes

- Add `rex-hosted-ci` to allow a draft when only predeclared `[hosted-ci]` tasks remain. The runner checks GitHub alongside review, returns failures to the coder and records successful verification.
- Gate human handoff on complete tasks, passing required checks and both sign-offs for the final revision.

## Impact

This extends the pending `rex-pr-loop` workflow for GitHub projects. Required checks now apply even without a marker. Projects with neither markers nor required checks keep the existing handoff. Preserve blocked worker handling and discussion verification from `rex/worker-exits`, `rex/agent-reviews` and `rex/review-threads`. See `shared/repository-checks` for local verification.
