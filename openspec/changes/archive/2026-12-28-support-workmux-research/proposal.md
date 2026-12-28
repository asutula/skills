# Accept research evidence in the workmux PR loop

## Why

A coder following Starter's research workflow currently cannot publish the required outcome or include a findings file. The runner treats both as edits to the agreed plan.

## What Changes

- Let callers of `workmux-pr-loop` finish a research change with its OKF references or reason for retaining nothing and an optional change-local `findings.md`.
- Keep the research question, stopping criterion and checklist protected through review and archive.

## Impact

This extends `workmux-pr-loop` → `Delegate an agreed OpenSpec plan` (WMX-10) with a research-specific evidence rule. It preserves `Independent OpenSpec review tasks`, `Archive in the reviewed PR`, other schemas and plain prompts. No requirement is superseded. The active `improve-rex-worker-diagnostics` change concerns a separate skill and can land independently.
