# Improve Rex worker diagnostics

## Why

A developer watching a review sees the same “Tool failed” message for an interrupted development server, a missing command and a failing test. A single tool result gives little indication of whether the worker needs help.

## What Changes

- Add `rex-worker-diagnostics` to retain the operation, show a short safe outcome and distinguish reported interruptions from possible ones across Codex, Claude Code, OpenCode and Pi.
- Help workers find the runner’s project tools and use the exact concept IDs returned by OKF searches.

## Impact

This extends the pending `rex-agent-activity` and `rex-run-overview` contracts for `rex-pr-loop`. Existing team files, permissions and completion rules in `rex/worker-exits` and `rex/agent-reviews` stay intact. The separate `workmux-pr-loop` skill is outside this change.
