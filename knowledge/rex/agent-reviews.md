---
type: Decision
title: Delegate OpenSpec work with agent sign-offs
description: Why Rex uses an isolated checkout and two agent comments for human handoff.
tags: [explanation, accepted]
generated: { by: agent/codex, at: "2026-12-19T03:51:21Z" }
status: stable
code_refs: [skills/rex-pr-loop/SKILL.md, skills/rex-pr-loop/scripts/review.py, skills/rex-pr-loop/scripts/placement.py, skills/rex-pr-loop/scripts/hosted_ci.py, skills/rex-pr-loop/scripts/agents.py]
sources:
  - id: owner
    title: Rex workflow choices
    resource: "Project owner and Codex, Rex workflow choices, 2026-12-17"
  - id: github
    title: Reviewing proposed changes in a pull request
    resource: https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/reviewing-proposed-changes-in-a-pull-request
  - id: ci
    title: Hosted CI workflow
    resource: "Project owner and Codex, hosted CI workflow, 2026-12-18"
  - id: team
    title: Per-role reasoning settings
    resource: "Project owner and Codex, per-role reasoning settings, 2026-12-18"
---

# Delegate OpenSpec work with agent sign-offs

## Context

GitHub prevents a pull request author from approving their own PR.[^github] Multiple local agents can share the same GitHub identity.

## Decision

On 2026-12-17 the project owner chose the current agent as orchestrator with separate coding, spec review and quality review roles. Each role defaults to Codex. The operator can select a different headless CLI and model per role. A new worktree includes the selected plan even when it has uncommitted edits. Both reviewers sign off in labeled PR comments on the latest commit. Human review follows.[^owner]

The project owner chose to keep Overview and the [PR viewer](review-threads.md) with the orchestrator when its Rex session is known. A background agent may serve multiple panes, so a launch with no reliable session ID gets a dedicated session. Sharing a session leaves each run's worktree and [worker exit checks](worker-exits.md) independent.[^owner]

On 2026-12-18 the project owner chose to allow predeclared `[hosted-ci]` tasks to remain open on a draft. The runner can verify GitHub checks only after pushing. It records that evidence once, then checks CI and obtains fresh agent sign-offs on the final revision. Required checks gate handoff even without a marked task.[^ci]

On 2026-12-18 the project owner chose a per-role `reasoning` field alongside `model`. Each CLI interprets its own levels. A shared scale would hide provider-specific variants and suggest comparable effort across different models. The runner shows the requested settings before launch and keeps them across turns. It leaves omitted settings to the CLI and stops if a worker rejects a selection.[^team]

## Alternatives and consequences

Formal approvals would require distinct reviewer identities. Revisit that option if agent decisions must count toward branch protection. Comment labels identify roles within a run and do not authenticate separate people. Keep the [repository checks](../shared/repository-checks.md) independent of those decisions.

Recording the first passing revision costs an extra review round. Writing every passing revision back into the checklist would trigger another revision indefinitely. The final result carries the last revision's evidence.

[^github]: GitHub Docs, Reviewing proposed changes in a pull request.
[^owner]: Project owner and Codex, Rex workflow choices, 2026-12-17.
[^ci]: Project owner and Codex, hosted CI workflow, 2026-12-18.
[^team]: Project owner and Codex, per-role reasoning settings, 2026-12-18.
