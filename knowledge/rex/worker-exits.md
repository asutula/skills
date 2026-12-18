---
type: Observation
title: Verify Rex worker exits
description: How login wrapping affected worker exit codes on macOS and how to confirm a missing wait result.
tags: [explanation]
generated: { by: agent/codex, at: "2026-12-18T00:56:27Z" }
status: stable
code_refs: [skills/rex-pr-loop/scripts/workers.py, skills/rex-pr-loop/scripts/agents.py, skills/rex-pr-loop/scripts/pane.py]
sources:
  - id: probe
    title: Detached block exit and recovery checks
    resource: "Local isolated Rex 1.0.1 server exercise on macOS by Codex, 2026-12-17"
  - id: activity
    title: Headless agent event streams and exit checks
    resource: "Local macOS CLI and Rex 1.0.1 tests with mock models and simulated GitHub, 2026-12-17"
---

# Verify Rex worker exits

On macOS with Rex 1.0.1 (API revision 31) on 2026-12-17, detached
`session.new_block` commands using `shell: "none"` with default login
handling could report zero after a child failed. Setting `login: false`
as well preserved exit codes 0, 1, 7 and 8. A child terminated by SIGTERM
produced `exit_code: -1` in Rex JSON.[^probe]

A sample worker emitted a done status and wrote a valid result before it
exited with code 7. The [review loop](agent-reviews.md) stopped before
publication. In a separate run with the first wait response dropped,
the same block retained its successful exit in `process.last_exit`.
Keeping the block available let the runner recover without repeating
the work.[^probe]

Role panes follow a worker's JSON event file. The detached block runs
the agent directly so its exit remains visible even if a role pane
closes. In isolated two-round tests, both Claude Code and Pi fixtures
completed the quality role alongside Codex and OpenCode fixtures. An
OpenCode fixture with a valid final event and exit code 7 stopped before
publication.[^activity]

The installed clients returned different end markers against a local
mock model. Pi 1.10.0 emitted `agent_settled` after `agent_end`. OpenCode
2.5.0 emitted a final `step_finish` with reason `stop`. Claude Code
2.1.337 returned `structured_output` in its success result. Codex
0.177.4 wrote the requested result file and ended with `turn.completed`.
These checks exercised the local CLI protocols with synthetic answers.
Actual model behavior and credentials can differ.[^activity]

Repeat the failure and recovery checks when changing the worker launch
options, Rex version or platform.

[^probe]: Local isolated Rex server, command fixtures and simulated PR run, 2026-12-17.

[^activity]: Isolated Rex 1.0.1, simulated GitHub and local model fixtures on macOS, 2026-12-17.
