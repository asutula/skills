# Where archive checks run

## Give the orchestrator one decision at archive time

`loop.py` stages assigned checkboxes after reviews clear. On the next
`advance`, `after_reviews` rechecks prerequisites and GitHub, claims the
stage, calls `plan.archive` and immediately publishes its return value.
Checking before that call misses the synced tree. Checking after it misses
the commit.

At each `archive-N`, read the reviewed coder checkout's instructions and
select the applicable local checks. Resolve uncertainty before advancing.
For example, the [Apex fix](https://github.com/asutula/apex-ii/commit/6db94cefe5a5e4e130b28a1828794a43f8dbdd3b)
requires the shared check and then a project command. Supply only the latter.

```sh
python3 "$loop" advance "$run" "$stage" --project-check '["pnpm","check"]'
```

Repeat the option for ordered commands. Accept a nonempty JSON array of
strings per command with a nonblank executable and no NULs. Reject the
retired runner as a selection. Use direct arguments and a trusted project
script for pipelines. Never evaluate documentation, shell strings or worker
output. Avoid secrets in arguments. The orchestrator is responsible for
matching the project instructions. The runner can enforce the selection
and its results, but cannot infer that the caller listed every obligation.

Use mutually exclusive `--no-project-checks` only when none apply.
Reject these flags outside archive stages. Check the selection before
claiming a passing archive stage so input errors are correctable. Preserve
pending CI and late-failure routing. Re-evaluate on each new archive attempt.

## Identify the target and protect the reviewed revision

Use the coder root from `rex/workmux-targets`. Treat the shared runner,
`.starter/agent-instructions.md`, the managed Starter workflow or the
`asutula/starter` source in Copier answers as Starter indicators. A generic
Copier file, OpenSpec directory or legacy script alone is insufficient.
A missing runner with remaining Starter indicators blocks publication.
Do not inspect version numbers or provide v2 support.

In `plan.archive`, keep the destination and sync receipt checks. Before
staging archive paths, use `team.run` with the coder root and existing
archive timeout for `sys.executable` plus `.starter/check.py`, then each
selected command. Follow the [v3.0.1 ownership guide](https://github.com/asutula/starter/blob/e276564a6d8b536ef8fbcd465211fae0d1db470d/template/knowledge/shared/repository-checks.md).
Keep the HEAD, index, archive-content and unexpected-file safeguards. A
failed check stops before commit. Keep any uncommitted archive, staged
checklist and stage guard for inspection. Report which check failed and
where to inspect it. Never automatically reset or replay. Feedback on a
published archive still uses the existing reversal and re-review path.

## Rollout

While this repo is on v2, use its contributor workflow directly for this
change. The updated skill cannot archive v2 targets. For linked installs,
update the source checkout. For vendored copies, compare local customizations
and refresh both skill directories in every installation location together.
Keep application requirements in project instructions and supply their
commands on advance. Verify the ordered checks in a disposable checkout
before retiring any downstream patch. Leave downstream repositories untouched.
