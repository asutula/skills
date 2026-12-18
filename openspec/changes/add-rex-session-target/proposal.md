# Keep review tabs with the orchestrator

## Why

Developers want to switch between the orchestrator, role activity and the PR without changing Rex sessions or losing focus.

## What Changes

- Add `rex-session-target` for the skill, runner and offline demo. Prefer the orchestrator's known session, support an explicit new session and retain a dedicated session when the caller cannot identify the originating session.
- Keep work, diagnostics and viewers separate when multiple runs share a session.

## Impact

Existing invocations without a target keep their dedicated sessions. This extends the pending `rex-pr-tab` and `rex-agent-activity` plans. The worktree, exit checks and GitHub handoff in `rex/agent-reviews`, `rex/worker-exits` and `rex/review-threads` stay independent of tab placement.
