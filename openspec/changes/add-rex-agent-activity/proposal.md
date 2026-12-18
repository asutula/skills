# Follow agent activity in Rex

## Why

Developers watching a review loop need to see each agent's current work and its history without interpreting raw terminal output or switching tabs each round.

## What Changes

- Add `rex-agent-activity` with one Overview tab containing an overview and three persistent role panes. Show concise activity and Rex status from structured headless events.
- Allow explicit per-role selection of Codex, Claude Code, OpenCode or Pi and a model, with Codex as the default. Provide a local demonstration without starting paid agents or publishing.

## Impact

Extend the pending `rex-pr-loop` and `rex-run-overview` plans, which assumed Codex. Keep their default worker, detached turn diagnostics, exit checks and GitHub handoff guarantees. Preserve `rex/worker-exits` and the review ownership in `rex/agent-reviews` and `rex/review-threads`. Existing sessions stay untouched.
