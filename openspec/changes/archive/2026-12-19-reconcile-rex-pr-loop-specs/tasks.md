# Reconcile the Rex PR loop specifications

## 1. Verify the published behavior against the runner

- [x] 1.1 Verify REX-01 and REX-02 with worktree, team selection and preview tests. Check that an incomplete or finished plan cannot launch workers.
- [x] 1.2 Verify REX-03 and REX-04 with simulated GitHub reviews for a mixed team, a pushed fix and a reply without edits.
- [x] 1.3 Verify OBS-01 and OBS-02 with a two-round simulation. Check pane reuse, detached blocks, saved events and terminal diagnostic identifiers.
- [x] 1.4 Verify THR-07 with simulated Rex and GitHub. Check the PR tab target, viewer closure and reopening, and review progress when tuicr is unavailable.

## 2. Confirm coverage

- [x] 2.1 Review the runner, related specs and knowledge, check acceptance evidence for all seven scenarios and run the repository regression checks.
