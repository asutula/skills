---
type: Decision
title: Delegate OpenSpec work with agent sign-offs
description: Why Rex uses an isolated checkout and two agent comments for human handoff.
tags: [explanation, accepted]
generated: { by: agent/codex, at: "2026-12-18T03:11:02Z" }
status: stable
code_refs: [skills/rex-pr-loop/SKILL.md, skills/rex-pr-loop/scripts/review.py, skills/rex-pr-loop/scripts/placement.py]
sources:
  - id: owner
    title: Rex workflow choices
    resource: "Project owner and Codex, Rex workflow choices, 2026-12-17"
  - id: github
    title: Reviewing proposed changes in a pull request
    resource: https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/reviewing-proposed-changes-in-a-pull-request
---

# Delegate OpenSpec work with agent sign-offs

## Context

GitHub prevents a pull request author from approving their own PR.[^github] Multiple local agents can share the same GitHub identity.

## Decision

On 2026-12-17 the project owner chose the current agent as orchestrator with separate coding, spec review and quality review roles. Each role defaults to Codex. The operator can select a different headless CLI and model per role. A new worktree includes the selected plan even when it has uncommitted edits. Both reviewers sign off in labeled PR comments on the latest commit. Human review follows.[^owner]

The project owner chose to keep Overview and the [PR viewer](review-threads.md) with the orchestrator when its Rex session is known. A background agent may serve multiple panes, so a launch with no reliable session ID gets a dedicated session. Sharing a session leaves each run's worktree and [worker exit checks](worker-exits.md) independent.[^owner]

## Alternatives and consequences

Formal approvals would require distinct reviewer identities. Revisit that option if agent decisions must count toward branch protection. Comment labels identify roles within a run and do not authenticate separate people. Keep the [repository checks](../shared/repository-checks.md) independent of those decisions.

[^github]: GitHub Docs, Reviewing proposed changes in a pull request.
[^owner]: Project owner and Codex, Rex workflow choices, 2026-12-17.
