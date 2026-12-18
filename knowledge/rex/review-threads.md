---
type: Decision
title: Track resolution for each agent finding
description: "Where to keep line, range, file and PR-wide discussions and how to verify closure independently of tuicr."
tags: [explanation, accepted]
generated: { by: agent/codex, at: "2026-12-18T01:09:14Z" }
status: stable
code_refs: [skills/rex-pr-loop/scripts/discussion.py, skills/rex-pr-loop/scripts/findings.py, skills/rex-pr-loop/scripts/view.py]
sources:
  - id: github
    title: GitHub pull request review thread fields and subject types
    resource: "https://docs.github.com/en/graphql/reference/pulls#pullrequestreviewthread"
  - id: owner
    title: Review scopes and ownership
    resource: "Project owner and Codex, threaded Rex review loop decisions, 2026-12-17"
  - id: viewer
    title: Local PR viewer checks
    resource: "Codex, isolated Rex 1.0.1 server and simulated GitHub with tuicr 0.31.0, 2026-12-17"
---

# Track resolution for each agent finding

## Context

The [two reviewers](agent-reviews.md) share a GitHub account. A role label identifies the worker within a run. GitHub supports native review threads for files and diff lines, including ranges. It tracks outdated and resolved states separately.[^github]

## Decision

On 2026-12-17 the project owner chose visible GitHub review discussions, reviewer-controlled resolution and a separate Rex tab for tuicr. The tab opens with the draft and stays available across rounds. The developer controls reloads and submission. Each code finding gets a native thread. PR-wide findings use a top-level comment with linked replies and the orchestrator records their status. Only the originating reviewer decides when a finding is resolved.[^owner]

## Alternatives and consequences

A file anchor for a PR-wide concern would imply a connection to a specific file. Linked PR comments avoid that ambiguity and lack a native Resolve button.[^owner] Keep the review state with the run for recovery.

In an isolated Rex session with tuicr 0.31.0 and simulated GitHub, a changed file lost its inline drafts in the new revision view. The default view also hid an outdated unresolved thread. The runner checks GitHub directly before handoff, independent of the viewer and [worker exit checks](worker-exits.md).[^viewer]

[^github]: GitHub GraphQL review threads.
[^owner]: Project owner and Codex, design of the threaded Rex review loop, 2026-12-17.
[^viewer]: Isolated Rex 1.0.1 and tuicr 0.31.0 PR reload and visibility checks, 2026-12-17.
