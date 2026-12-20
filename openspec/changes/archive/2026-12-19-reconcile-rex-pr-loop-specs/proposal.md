# Reconcile the Rex PR loop specifications

## Why

Operators and agents still encounter requirements that assume Codex for every role, a single tab for the entire run and a floating PR viewer. Later changes introduced configurable teams and a separate PR tab without revising those requirements.

## What Changes

- Modify `rex-pr-loop` to use each role’s selected agent, with Codex as the default.
- Modify `rex-run-overview` to distinguish the four persistent panes from detached worker turns and the optional PR tab.
- Modify `rex-review-threads` to describe viewing the discussion in the run’s separate PR tab.

## Impact

These corrections align the published requirements with the existing behavior in `rex-agent-activity` and `rex-pr-tab`. Operators keep the same commands, team files, diagnostics and GitHub review process described in `rex/agent-reviews`, `rex/worker-exits` and `rex/review-threads`. No runtime changes or migration are planned.
