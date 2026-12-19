# Configure model and reasoning per Rex role

Follow the [native CLI mappings and example team](design.md).

## 1. Parse and preview team settings

- [x] 1.1 Extend `agents.team` and the runner’s help and offline preview. Verify TEAM-01 and TEAM-02 with mixed teams, model-only and reasoning-only roles, inline settings, omitted roles and a run without a team file. Assert that preview starts no workers and makes no service calls.
- [x] 1.2 Add validation and role-specific errors for TEAM-03 and TEAM-04. Exercise invalid types, unsafe strings, unknown keys, fixed level sets, missing OpenCode model IDs and duplicate inline settings in preview and publication. Assert rejection before side effects.

## 2. Launch and verify workers

- [x] 2.1 Map overrides to native arguments in `agents.launch_args`. Test TEAM-02 and TEAM-05 against exact argument lists for all four CLIs in coder and reviewer modes, including omissions, a custom variant and a Pi model ID containing a colon. Confirm reviewer permissions stay intact.
- [x] 2.2 Exercise TEAM-06 and TEAM-07 in simulated mixed-team rounds. Compare each role’s preview, saved settings and launch across a fix. Simulate a rejected combination and verify that the runner stops without fallback or publication of the failed turn.
- [x] 2.3 Update `team.example.toml`, `SKILL.md` and the README with role examples, native values, defaults and provider limits. Preview the sample in a local fixture and confirm TEAM-01.
- [x] 2.4 Review code, contracts, evidence and project knowledge. Record and check acceptance for TEAM-01 through TEAM-07 against the tested revision and run `python3 scripts/check.py` on the final tree.
