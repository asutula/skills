---
type: Observation
title: Verify Rex worker exits
description: How login wrapping affected worker exit codes on macOS and how to confirm a missing wait result.
tags: [explanation]
generated: { by: agent/codex, at: "2026-12-17T19:42:39Z" }
status: stable
code_refs: [skills/rex-pr-loop/scripts/workers.py]
sources:
  - id: probe
    title: Detached block exit and recovery checks
    resource: "Local isolated Rex 1.0.1 server exercise on macOS by Codex, 2026-12-17"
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

Repeat the failure and recovery checks when changing the worker launch
options, Rex version or platform.

[^probe]: Local isolated Rex server, command fixtures and simulated PR run, 2026-12-17.
