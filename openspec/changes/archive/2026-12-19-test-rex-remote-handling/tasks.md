# Test Rex publication with missing or invalid remotes

## Scope

The PR introduces the Rex PR loop described by `add-rex-pr-loop`. This follow-up
covers its existing remote checks in `skills/rex-pr-loop/scripts/run.py` and
`review.py`, especially REX-02 and REX-07. The review fixes also restore
checkout isolation (REX-01) and allow a revision to reach the same PR
(REX-03) while rejecting unexpected heads (REX-06).
Exercise the runner offline using isolated Git repositories. The PR summary
should cover both the skill and this additional coverage.

## Tasks

- [x] 1. Establish the baseline with `python3 scripts/check.py --app-only` and inspect the existing preview and publication paths.
- [x] 2. Extend the tests for a missing origin and an unsupported push URL. Verify preview reports publication unavailable and live mode fails before contacting GitHub, creating a worktree or launching workers. Include a valid HTTPS GitHub origin as a positive control. Keep all tests offline.
- [x] 3. Run `python3 scripts/check.py` and confirm the remote cases and existing checks pass.
- [x] 4. Review the skill instructions, generated references and `rex/agent-reviews` for drift.
- [x] 5. Reproduce and prevent a second Git URL rewrite during publication. Verify the base fetch preserves the operator's `FETCH_HEAD` (REX-01).
- [x] 6. Reproduce an initial branch collision and a rewind after verification. Require both to interrupt publication without a handoff (REX-06). Rerun repository checks.
- [x] 7. Reproduce a stale PR read after a revision push. Retry only reads of the previously verified head for a bounded interval. Verify offline that writes occur once and persistent or unexpected mismatches stop the run with diagnostics (REX-03, REX-06).
- [x] 8. Reproduce a remote advance hidden by a stale PR response during sign-off. Verify the exact branch at the validated push URL before handoff and stop on a mismatch, missing branch or read failure (REX-05, REX-06).
- [x] 9. Isolate workspace tests from system and global Git settings. Verify the HTTPS control with inherited URL rewrites and rerun repository checks.
- [x] 10. Reproduce inherited Git overrides during fixture setup. Clear them before initialization and verify the caller's index stays byte-for-byte unchanged.
- [x] 11. Protect the operator's checkout from inherited Git overrides during the Rex run (REX-01). Verify worktree and index isolation offline and rerun repository checks.
