# Add engineering review to workmux

## Why

A PR can meet its behavior requirements and pass regression tests while violating a project's architecture or tooling decisions.

## What Changes

- Add a dedicated engineering reviewer to `workmux-pr-loop`. Require evidence of the relevant guidance and implementation patterns checked. Keep preferences advisory.
- Require all three reviewers on every revision, including the OpenSpec archive. This adds one persistent Codex conversation per run.

## Impact

In `workmux-pr-loop`, update `Visible workmux team`, `Review cycle`, `PR checks as coder feedback` and `Archive in the reviewed PR` to replace the two-reviewer requirement with three. Add `Engineering review` and preserve `Reviewer-owned GitHub threads`. Use the same Rex targeting as `rex/workmux-targets`. The active `improve-rex-worker-diagnostics` change addresses separate workers and can ship independently.
