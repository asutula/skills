---
type: Observation
title: Target workmux agents in Rex
description: "Which identifiers workmux accepts for status, wait and send in a dedicated Rex session."
tags: [explanation]
generated: { by: agent/codex, at: "2026-12-28T03:06:50Z" }
status: stable
code_refs: [skills/workmux-pr-loop/scripts/team.py, skills/workmux-pr-loop/scripts/loop.py, tests/test_workmux.py]
sources:
  - resource: "Rex 1.0.1 and workmux 0.1.287 on macOS with simulated agents, 2026-12-19"
    id: probe
    title: Private Rex server and workmux command exercise
  - resource: "Rex 1.0.1 and workmux 0.1.290 on macOS with simulated agents, 2026-12-24"
    id: four
    title: Four workers on a private Rex server at two dashboard sizes
---

# Target workmux agents in Rex

Workmux 0.1.287 accepted a full Rex block ID for `send` and `capture`. Passing that same ID to `status --json` produced a target resolution error. Listing repository agents returned the block ID as `pane_id`, alongside the worktree path and branch. A worktree name worked for `wait`.[^probe]

For a background caller, the block created for the dashboard provided a known session anchor. Setting `REX_BLOCK` to this anchor and `REX_SERVER` to the local endpoint let workmux open agent tabs without changing focus. The session dashboard showed those agents and excluded a second session on the same server.[^probe]

For an OpenSpec proposal, `add --headless --json` returned the worktree path and handle before an agent started. Workmux normalized underscores in a supplied name. Lowercase letters, digits and single hyphens preserved the chosen handle. In a fresh checkout, `open --prompt` then started the agent without creating a local `.workmux` directory. Check that any result files are ignored before dispatch.[^probe]

The Agents preview follows the bottom of the captured terminal. On a 96-row test screen with output ending at row 47 and a footer at row 89, the default preview in a 72-row dashboard showed only the footer. Ctrl+U scrolled back to the messages. A 75% preview in an 83-row dashboard showed the last nine messages automatically. In a 20-row dashboard, 75% left room for three agent rows while 80% left room for two.[^probe]

With workmux 0.1.290, a 68% preview kept the coder and all three reviewer rows visible in the Agents dashboard at both 160×20 and 160×83.[^four]

The offline skills suite uses simulated dispatch in `tests/test_workmux.py`. Run it separately from the [shared checks](../shared/repository-checks.md). Repeat the private server exercise when changing backends or updating workmux. Check real Codex hook availability separately.

[^probe]: Local Rex 1.0.1 and workmux 0.1.287 on macOS with simulated agents, 2026-12-19.

[^four]: Private Rex 1.0.1 session on macOS with workmux 0.1.290 and simulated Codex workers, 2026-12-24.
