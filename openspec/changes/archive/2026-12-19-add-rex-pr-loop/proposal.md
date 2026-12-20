# Delegate an OpenSpec change in Rex

## Why

A developer with a ready plan wants to return to an open PR with the implementation, discussion and two independent reviews available in one place.

## What Changes

- Add `rex-pr-loop` so an orchestrator can delegate to a coder, publish the coder's PR, run two reviewers in parallel and route their comments back to the coder until both sign off on the same commit.

## Impact

Opt-in for GitHub repositories using OpenSpec. Agent comments share the operator's GitHub identity. Formal reviews, merge decisions and OpenSpec archival remain with the developer. Existing workflows are unchanged.
