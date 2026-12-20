# Improve Rex worker diagnostics

## Why

A developer watching a review sees the same “Tool failed” message for an interrupted development server, a missing command and a failing test. A single tool result gives little indication of whether the worker needs help.

## What Changes

- Add `rex-worker-diagnostics` to retain the operation, show a short safe outcome and distinguish reported interruptions from possible ones across Codex, Claude Code, OpenCode and Pi.
- Help workers find the runner’s project tools and use the exact concept IDs returned by OKF searches.

## Impact

For `rex-pr-loop`, this extends the published `rex-agent-activity` requirement `Show agent activity` with safe tool outcomes in each role pane. Under `rex-run-overview` → `Show one run overview`, raw diagnostics remain available separately for each turn.

Tool discovery preserves team settings and reviewer permissions under `rex-agent-activity` → `Select workers per role`. Tool outcomes remain informational. The checks in `rex-agent-activity` → `Verify worker results independently` and `rex-run-overview` → `Require evidence of completion` stay unchanged, consistent with `rex/worker-exits` and `rex/agent-reviews`.

No published requirement is superseded. Both capabilities are already published and no other active change needs to land first. The separate `workmux-pr-loop` skill is outside this change.
