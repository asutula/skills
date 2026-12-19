---
type: Observation
title: Target workmux agents in Rex
description: "Which identifiers workmux accepts for status, wait and send in a dedicated Rex session."
tags: [explanation]
generated: { by: agent/codex, at: "2026-12-19T18:48:45Z" }
status: stable
code_refs: [skills/workmux-pr-loop/scripts/team.py, skills/workmux-pr-loop/scripts/loop.py]
sources:
  - resource: "Rex 1.0.1 and workmux 0.1.287 on macOS with simulated agents, 2026-12-19"
    id: probe
    title: Private Rex server and workmux command exercise
---

# Target workmux agents in Rex

Workmux 0.1.287 accepted a full Rex block ID for `send` and `capture`. Passing that same ID to `status --json` produced a target resolution error. Listing repository agents returned the block ID as `pane_id`, alongside the worktree path and branch. A worktree name worked for `wait`.[^probe]

For a background caller, the block created for the dashboard provided a known session anchor. Setting `REX_BLOCK` to this anchor and `REX_SERVER` to the local endpoint let workmux open agent tabs without changing focus. The session dashboard showed those agents and excluded a second session on the same server.[^probe]

For an OpenSpec proposal, `add --headless --json` returned the worktree path and handle before an agent started. Workmux normalized underscores in a supplied name. Lowercase letters, digits and single hyphens preserved the chosen handle. In a fresh checkout, `open --prompt` then started the agent without creating a local `.workmux` directory. Check that any result files are ignored before dispatch.[^probe]

The [repository checks](../shared/repository-checks.md) use simulated dispatch. Repeat the private server exercise when changing backends or updating workmux. Check real Codex hook availability separately.

[^probe]: Local Rex 1.0.1 and workmux 0.1.287 on macOS with simulated agents, 2026-12-19.
