# Name the workmux orchestrator tab

## Why

Developers switching between runs need to find the conversation coordinating a specific OpenSpec change.

## What Changes

- In `workmux-pr-loop`, use the full OpenSpec change name as the orchestrator tab title on launch.

## Impact

This adds `Name the orchestrator tab` alongside `Visible workmux team` and `Delegate an agreed OpenSpec plan` in `workmux-pr-loop`. Existing session and worker names and plain prompt launches stay unchanged. Follow `rex/workmux-targets` for safe targeting. The active `improve-rex-worker-diagnostics` change concerns separate workers and can ship independently.
