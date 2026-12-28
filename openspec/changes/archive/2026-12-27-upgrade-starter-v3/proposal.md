# Upgrade this repository to Starter 3.0.1

## Why

The current contributor command and CI job run both the skills tests and
shared checks. The new Starter job verifies only contracts and knowledge.
Replacing the job alone would silently drop the entire offline suite.

## What Changes

- Add `repository-verification` for contributors, agents and CI. Upgrade
  Copier from the v2.3.0 template to v3.0.1 and keep one managed shared job
  alongside a project-owned skills test job.
- **Breaking** for callers of `scripts/check.py` and `--app-only`. Replace
  the combined runner and application registry with documented, independent
  commands. Require both checks on the final archived tree.

## Impact

No published skill requirement defines this repository's contributor CLI.
Preserve `workmux-pr-loop` → `PR checks as coder feedback` and
`rex-hosted-ci` → `Check GitHub for the reviewed revision`. This changes
the jobs those consumers see here, without changing their verdict rules
or GitHub branch protection. See `shared/repository-checks` and
`rex/agent-reviews`.

Land `update-pr-loop-verification` first. It owns the distributed skills,
including `workmux-pr-loop` → `Archive in the reviewed PR`. Keep its README
instructions when updating contributor setup. The separate
`improve-rex-worker-diagnostics` proposal can publish independently, but
its task 3.2 names the retired runner. If still active, its owner must
reconcile that task and review workflow drift before the updated shared
check can pass. Preserve all historical evidence.
