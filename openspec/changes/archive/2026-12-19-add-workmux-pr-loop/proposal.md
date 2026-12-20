# Workmux PR loop

## Why

A developer wants to give the calling agent a prompt and watch a coder and two reviewers take it through a pull request to human review.

## What Changes

- Add `workmux-pr-loop` with persistent workmux agents in Rex, targeted GitHub reviews and replies, and a handoff tied to two approvals of the same revision.
- Each reviewer decides when to resolve each of their own findings. The caller needs permission to resolve those threads on GitHub and verifies resolution before archive and handoff.
- Use GitHub checks on the reviewed commit as coder feedback alongside inline requests. Wait for outstanding checks before handoff.
- Optionally start from a pending local OpenSpec change. Transfer and commit the agreed plan on the workmux branch, apply it, verify acceptance, archive within the same PR and repeat reviews and checks before handoff.

## Impact

This standalone skill uses the installed workmux, Rex, agent and GitHub CLIs. The caller coordinates turns, publication and handoff and needs read access to GitHub check results. Repositories without reported checks still use the two reviews. OpenSpec is optional. In that mode the caller cleans up only the transferred changes in the original checkout after verifying the proposal commit. See OKF `rex/workmux-targets` for session targeting.
