# Move verification without losing the offline suite

## Establish application coverage first

At `37b73d3`, `scripts/app-tests.json` lists one command,
`python3 -m unittest discover -s tests -v`. The only tracked CI job runs
it through `scripts/check.py`. The Workmux tests invoke real Git and OpenSpec
in temporary repositories. A bare Python job without the pinned OpenSpec
CLI would lose that setup. Keep the existing project workflow's checkout,
mise setup and event coverage for a distinct `Skills tests` job. Run
discovery directly with the tools on PATH. The old build-dependency step
is conditional on a Starter distribution checkout and unused here.

Follow the [3.0.1 migration procedure](https://github.com/asutula/starter/blob/e276564a6d8b536ef8fbcd465211fae0d1db470d/template/knowledge/shared/repository-checks.md#migrate-from-the-application-registry).
Introduce and verify the project job in a separate commit while the
combined job still exists. Use an authorized disposable CI revision for a
deliberate failure. Keep that failure out of the migration branch. The old
combined job can also fail at this point. After the split, confirm that the
same probe fails only the skills job. Hold the switch if coverage is missing.

At planning time GitHub reported no protection, required checks or applicable
rules on `main`. Recheck before rollout. If protection has changed, preserve
the application gate before retiring the old one and verify any workflow
bindings and merge queue. Changing repository policy is outside this plan.

## Pin the release and reconcile ownership

Copier 9.19.1 is available. Use a clean migration checkout containing the
plan and verified CI commit. The original worktree has two untracked files,
`.starter/check.py` and `.github/workflows/starter.yml`, both byte-identical
at inspection to the [v3.0.1 distribution](https://github.com/asutula/starter/tree/e276564a6d8b536ef8fbcd465211fae0d1db470d/template).
Recompare before integration, preserve local work and resolve divergence
explicitly. Publishing the new workflow alongside the old job under the
same display name would give two different meanings to one status.

Use `copier update --defaults --vcs-ref v3.0.1`. Review the generated
answers, shared instructions, runner, workflow, shared knowledge and
`openspec/change_links.py`. Copier excludes the project workflow and
registry from the new template. Check what survived and remove the old
combined job, registry and runner together. Keep the project-owned skills
job. Neither shared tool pin changes in this release. Retain project
customizations, published specs and historical records.

## Plan for instruction drift

Use the repository's apply workflow directly for this migration. Workmux
guards the agreed plan against edits to workflow records, and its coder
cannot complete pre-switch hosted verification before opening a draft.
The migration needs a reviewed workflow change while it is active.

`openspec/workflow.py` fingerprints both instruction files.
`openspec/check_contracts.py` checks every active baseline. Once the
instructions change, stop affected work, review the diff and its effect
on each change's completed and pending tasks with the user, then record
only actual authorized reviews. The eight diagnostics tasks were open
at inspection. Its verification command needs revision if still pending,
without changing DIAG-01 through DIAG-10. Coordinate that update separately
with its owner or finish it before migration. Do not silently rewrite
another plan or copy a prior sign-off. Recheck every active change before
claiming the shared check passes.
