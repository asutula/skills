# Configure model and reasoning per Rex role

## Why

A developer may want a thorough spec review and a faster coding turn, even when both use the same model. The existing `--team` file selects an agent and optional model per role, but has no separate reasoning setting.

## What Changes

- Add `rex-team-reasoning`. Accept optional `reasoning` alongside `model` for the coder, spec reviewer and quality reviewer. Preview each request, catch conflicting settings locally and use each CLI’s native controls on every turn.

## Impact

Existing team files, model overrides and omitted roles retain their behavior. This extends the pending `rex-agent-activity` selection contract (ACT-01) and keeps the role boundaries and completion checks in `rex/agent-reviews` and `rex/worker-exits`. The orchestrator’s own model and settings stay unchanged.
