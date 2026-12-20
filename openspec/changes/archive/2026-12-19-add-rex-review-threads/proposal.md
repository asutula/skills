# Review and resolve individual findings in Rex

## Why

Developers following a multi-round review need to see which findings remain open and which fixes a reviewer verified.

## What Changes

- Add `rex-review-threads` for agent findings on a line, range, file or whole PR, explicit replies and resolutions, and an optional tuicr view over Overview.

## Impact

New live runs start a draft PR and publish discussions under the operator's GitHub login. Keep the two agent sign-offs in `rex/agent-reviews` and the exit checks in `rex/worker-exits`. The internal worker output schema changes. Existing runs, preview and the final handoff format stay intact.
