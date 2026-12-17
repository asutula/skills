# Test Rex publication with missing or invalid remotes

## Scope

The PR introduces the Rex PR loop described by `add-rex-pr-loop`. This follow-up
covers its existing remote checks in `skills/rex-pr-loop/scripts/run.py` and
`review.py`, especially REX-02 and REX-07. Preserve behavior. Exercise the
runner offline using isolated Git repositories. The PR summary should cover
both the skill and this additional coverage.

## Tasks

- [x] 1. Establish the baseline with `python3 scripts/check.py --app-only` and inspect the existing preview and publication paths.
- [x] 2. Extend the tests for a missing origin and an unsupported push URL. Verify preview reports publication unavailable and live mode fails before contacting GitHub, creating a worktree or launching workers. Include a valid HTTPS GitHub origin as a positive control. Keep all tests offline.
- [x] 3. Run `python3 scripts/check.py` and confirm the remote cases and existing checks pass.
- [x] 4. Review the skill instructions, generated references and `rex/agent-reviews` for drift.
